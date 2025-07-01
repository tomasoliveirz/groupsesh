"""
Command Handlers - Implementação CQRS
====================================

Handlers de comandos que implementam operações de escrita
seguindo o padrão Command Query Responsibility Segregation (CQRS).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Set, List
from datetime import date, datetime

from ..domain.entities import Survey, Participant, Email, SurveyTitle, ParticipantName
from ..domain.services import SurveyValidationService, SurveyAnalysisService
from .unit_of_work import SurveyUnitOfWork


# Command Objects
@dataclass
class CreateSurveyCommand:
    """Comando para criar nova survey"""
    title: str
    description: Optional[str]
    admin_email: str
    admin_name: str
    creator_id: Optional[int] = None
    admin_availability_dates: Optional[Set[date]] = None


@dataclass
class JoinSurveyCommand:
    """Comando para participar de survey"""
    survey_token: str
    participant_name: str
    participant_email: str
    availability_dates: Set[date]
    user_id: Optional[int] = None


@dataclass
class UpdateParticipantAvailabilityCommand:
    """Comando para atualizar disponibilidade de participante"""
    survey_token: str
    participant_email: str
    availability_dates: Set[date]


@dataclass
class ExtendSurveyExpirationCommand:
    """Comando para estender expiração de survey"""
    survey_token: str
    days_to_extend: int


@dataclass
class DeactivateSurveyCommand:
    """Comando para desativar survey"""
    survey_token: str


# Command Results
@dataclass
class CommandResult:
    """Resultado base de comando"""
    success: bool
    message: str
    errors: List[str] = None


@dataclass
class CreateSurveyResult(CommandResult):
    """Resultado de criação de survey"""
    survey_id: Optional[int] = None
    survey_token: Optional[str] = None
    admin_url: Optional[str] = None
    participant_url: Optional[str] = None


@dataclass
class JoinSurveyResult(CommandResult):
    """Resultado de participação em survey"""
    participant_id: Optional[int] = None
    is_admin: bool = False
    is_update: bool = False


# Command Handlers
class CommandHandler(ABC):
    """Interface base para command handlers"""
    
    @abstractmethod
    def handle(self, command) -> CommandResult:
        """Executa o comando"""
        pass


class CreateSurveyCommandHandler(CommandHandler):
    """Handler para criação de surveys"""
    
    def __init__(self, uow_factory, validation_service: SurveyValidationService):
        self.uow_factory = uow_factory
        self.validation_service = validation_service
    
    def handle(self, command: CreateSurveyCommand) -> CreateSurveyResult:
        """Executa comando de criação de survey"""
        try:
            # Validar dados
            errors = self.validation_service.validate_survey_creation(
                command.title, command.admin_email, command.admin_name
            )
            
            if errors:
                return CreateSurveyResult(
                    success=False,
                    message="Dados inválidos para criação da survey",
                    errors=errors
                )
            
            # Executar em transação
            with self.uow_factory.create() as uow:
                # Criar survey
                survey = Survey(
                    title=SurveyTitle(command.title),
                    admin_email=Email(command.admin_email),
                    admin_name=ParticipantName(command.admin_name),
                    description=command.description,
                    creator_id=command.creator_id
                )
                
                uow.survey_repository.add(survey)
                
                # Criar participante admin se disponibilidades fornecidas
                if command.admin_availability_dates:
                    admin_participant = Participant(
                        name=ParticipantName(command.admin_name),
                        email=Email(command.admin_email),
                        survey=survey,
                        is_admin=True,
                        user_id=command.creator_id
                    )
                    
                    admin_participant.set_availability_dates(command.admin_availability_dates)
                    uow.participant_repository.add(admin_participant)
                
                uow.commit()
                
                # Gerar URLs
                admin_url = f"/dashboard/{survey.token}"
                participant_url = f"/survey/{survey.token}"
                
                return CreateSurveyResult(
                    success=True,
                    message="Survey criada com sucesso",
                    survey_id=survey.id,
                    survey_token=str(survey.token),
                    admin_url=admin_url,
                    participant_url=participant_url
                )
                
        except Exception as e:
            return CreateSurveyResult(
                success=False,
                message=f"Erro ao criar survey: {str(e)}",
                errors=[str(e)]
            )


class JoinSurveyCommandHandler(CommandHandler):
    """Handler para participação em surveys"""
    
    def __init__(self, uow_factory, validation_service: SurveyValidationService):
        self.uow_factory = uow_factory
        self.validation_service = validation_service
    
    def handle(self, command: JoinSurveyCommand) -> JoinSurveyResult:
        """Executa comando de participação em survey"""
        try:
            # Validar dados
            errors = self.validation_service.validate_participant_data(
                command.participant_name,
                command.participant_email,
                command.availability_dates
            )
            
            if errors:
                return JoinSurveyResult(
                    success=False,
                    message="Dados inválidos para participação",
                    errors=errors
                )
            
            # Executar em transação
            with self.uow_factory.create() as uow:
                # Buscar survey
                survey = uow.survey_repository.get_by_token(command.survey_token)
                if not survey:
                    return JoinSurveyResult(
                        success=False,
                        message="Survey não encontrada",
                        errors=["Token de survey inválido"]
                    )
                
                # Verificar se survey está ativa
                if survey.is_expired:
                    return JoinSurveyResult(
                        success=False,
                        message="Survey expirada",
                        errors=["Survey não está mais ativa"]
                    )
                
                # Verificar se participante já existe
                existing_participant = uow.participant_repository.get_by_survey_and_email(
                    survey.id, command.participant_email
                )
                
                is_admin = survey.is_admin_participant(Email(command.participant_email))
                
                if existing_participant:
                    # Atualizar participante existente
                    existing_participant.set_availability_dates(command.availability_dates)
                    uow.participant_repository.update(existing_participant)
                    
                    uow.commit()
                    
                    return JoinSurveyResult(
                        success=True,
                        message="Disponibilidade atualizada com sucesso",
                        participant_id=existing_participant.id,
                        is_admin=is_admin,
                        is_update=True
                    )
                else:
                    # Criar novo participante
                    participant = Participant(
                        name=ParticipantName(command.participant_name),
                        email=Email(command.participant_email),
                        survey=survey,
                        is_admin=is_admin,
                        user_id=command.user_id
                    )
                    
                    participant.set_availability_dates(command.availability_dates)
                    uow.participant_repository.add(participant)
                    
                    uow.commit()
                    
                    return JoinSurveyResult(
                        success=True,
                        message="Participação registrada com sucesso",
                        participant_id=participant.id,
                        is_admin=is_admin,
                        is_update=False
                    )
                    
        except Exception as e:
            return JoinSurveyResult(
                success=False,
                message=f"Erro ao participar da survey: {str(e)}",
                errors=[str(e)]
            )


class UpdateParticipantAvailabilityCommandHandler(CommandHandler):
    """Handler para atualização de disponibilidade"""
    
    def __init__(self, uow_factory, validation_service: SurveyValidationService):
        self.uow_factory = uow_factory
        self.validation_service = validation_service
    
    def handle(self, command: UpdateParticipantAvailabilityCommand) -> CommandResult:
        """Executa comando de atualização de disponibilidade"""
        try:
            # Validar dados
            errors = self.validation_service.validate_participant_data(
                "N/A",  # Nome não é validado na atualização
                command.participant_email,
                command.availability_dates
            )
            
            if errors:
                return CommandResult(
                    success=False,
                    message="Dados inválidos para atualização",
                    errors=errors
                )
            
            # Executar em transação
            with self.uow_factory.create() as uow:
                # Buscar survey
                survey = uow.survey_repository.get_by_token(command.survey_token)
                if not survey:
                    return CommandResult(
                        success=False,
                        message="Survey não encontrada",
                        errors=["Token de survey inválido"]
                    )
                
                # Buscar participante
                participant = uow.participant_repository.get_by_survey_and_email(
                    survey.id, command.participant_email
                )
                
                if not participant:
                    return CommandResult(
                        success=False,
                        message="Participante não encontrado",
                        errors=["Email não registrado nesta survey"]
                    )
                
                # Atualizar disponibilidades
                participant.set_availability_dates(command.availability_dates)
                uow.participant_repository.update(participant)
                
                uow.commit()
                
                return CommandResult(
                    success=True,
                    message="Disponibilidade atualizada com sucesso"
                )
                
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Erro ao atualizar disponibilidade: {str(e)}",
                errors=[str(e)]
            )


class ExtendSurveyExpirationCommandHandler(CommandHandler):
    """Handler para extensão de expiração de survey"""
    
    def __init__(self, uow_factory):
        self.uow_factory = uow_factory
    
    def handle(self, command: ExtendSurveyExpirationCommand) -> CommandResult:
        """Executa comando de extensão de expiração"""
        try:
            if command.days_to_extend <= 0:
                return CommandResult(
                    success=False,
                    message="Dias para extensão deve ser maior que zero",
                    errors=["Valor inválido para extensão"]
                )
            
            # Executar em transação
            with self.uow_factory.create() as uow:
                # Buscar survey
                survey = uow.survey_repository.get_by_token(command.survey_token)
                if not survey:
                    return CommandResult(
                        success=False,
                        message="Survey não encontrada",
                        errors=["Token de survey inválido"]
                    )
                
                # Estender expiração
                survey.extend_expiration(command.days_to_extend)
                uow.survey_repository.update(survey)
                
                uow.commit()
                
                return CommandResult(
                    success=True,
                    message=f"Expiração estendida em {command.days_to_extend} dias"
                )
                
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Erro ao estender expiração: {str(e)}",
                errors=[str(e)]
            )


class DeactivateSurveyCommandHandler(CommandHandler):
    """Handler para desativação de survey"""
    
    def __init__(self, uow_factory):
        self.uow_factory = uow_factory
    
    def handle(self, command: DeactivateSurveyCommand) -> CommandResult:
        """Executa comando de desativação de survey"""
        try:
            # Executar em transação
            with self.uow_factory.create() as uow:
                # Buscar survey
                survey = uow.survey_repository.get_by_token(command.survey_token)
                if not survey:
                    return CommandResult(
                        success=False,
                        message="Survey não encontrada",
                        errors=["Token de survey inválido"]
                    )
                
                # Desativar survey
                survey.deactivate()
                uow.survey_repository.update(survey)
                
                uow.commit()
                
                return CommandResult(
                    success=True,
                    message="Survey desativada com sucesso"
                )
                
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Erro ao desativar survey: {str(e)}",
                errors=[str(e)]
            ) 