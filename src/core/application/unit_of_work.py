"""
Unit of Work Pattern - Garantia de Transações ACID
=================================================

Implementação do padrão Unit of Work para garantir transações ACID
e consistência de dados em operações complexas.
"""

from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable
from contextlib import contextmanager
from datetime import datetime

from ..domain.entities import Survey, Participant, DomainEvent


@runtime_checkable
class Repository(Protocol):
    """Protocolo para repositórios"""
    
    def add(self, entity) -> None:
        """Adiciona entidade ao repositório"""
        ...
    
    def update(self, entity) -> None:
        """Atualiza entidade no repositório"""
        ...
    
    def delete(self, entity) -> None:
        """Remove entidade do repositório"""
        ...


class UnitOfWork(ABC):
    """Interface para Unit of Work"""
    
    @abstractmethod
    def __enter__(self):
        """Inicia transação"""
        pass
    
    @abstractmethod
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Finaliza transação"""
        pass
    
    @abstractmethod
    def commit(self) -> None:
        """Confirma transação"""
        pass
    
    @abstractmethod
    def rollback(self) -> None:
        """Desfaz transação"""
        pass


class SurveyUnitOfWork(UnitOfWork):
    """Implementação específica do Unit of Work para Surveys"""
    
    def __init__(self, survey_repository, participant_repository, availability_repository):
        self.survey_repository = survey_repository
        self.participant_repository = participant_repository
        self.availability_repository = availability_repository
        self._committed = False
    
    def __enter__(self):
        """Inicia transação"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Finaliza transação"""
        if exc_type is not None:
            self.rollback()
        elif not self._committed:
            self.rollback()
    
    def commit(self) -> None:
        """Confirma transação"""
        if self._committed:
            raise RuntimeError("Transação já foi confirmada")
        
        try:
            # Persistir mudanças
            self.survey_repository.commit()
            self.participant_repository.commit()
            self.availability_repository.commit()
            self._committed = True
            
        except Exception as e:
            self.rollback()
            raise e
    
    def rollback(self) -> None:
        """Desfaz transação"""
        try:
            self.survey_repository.rollback()
            self.participant_repository.rollback()
            self.availability_repository.rollback()
        except Exception:
            pass


class UnitOfWorkFactory:
    """Factory para criação de Unit of Work"""
    
    def __init__(self, survey_repository, participant_repository, availability_repository):
        self.survey_repository = survey_repository
        self.participant_repository = participant_repository
        self.availability_repository = availability_repository
    
    def create(self) -> SurveyUnitOfWork:
        """Cria nova instância de Unit of Work"""
        return SurveyUnitOfWork(
            self.survey_repository,
            self.participant_repository,
            self.availability_repository
        )


# Decorator para transações automáticas
def transactional(func):
    """Decorator para métodos que precisam de transação"""
    def wrapper(self, *args, **kwargs):
        with self.uow_factory.create() as uow:
            # Injeta UoW no serviço
            self.uow = uow
            result = func(self, *args, **kwargs)
            uow.commit()
            return result
    return wrapper


# Exemplo de uso em serviços de aplicação
class SurveyApplicationService:
    """Serviço de aplicação com transações automáticas"""
    
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self.uow_factory = uow_factory
    
    @transactional
    def create_survey_with_admin_participation(self, survey_data: dict, admin_availability: set) -> Survey:
        """Cria survey e registra participação do admin em uma transação"""
        # Criar survey
        survey = Survey(
            title=SurveyTitle(survey_data['title']),
            admin_email=Email(survey_data['admin_email']),
            admin_name=ParticipantName(survey_data['admin_name']),
            description=survey_data.get('description')
        )
        
        self.uow.surveys.add(survey)
        
        # Criar participante admin
        admin_participant = Participant(
            name=ParticipantName(survey_data['admin_name']),
            email=Email(survey_data['admin_email']),
            survey=survey,
            is_admin=True
        )
        
        # Definir disponibilidades do admin
        admin_participant.set_availability_dates(admin_availability)
        
        self.uow.participants.add(admin_participant)
        
        return survey
    
    @transactional
    def add_participant_with_availability(self, survey_token: str, participant_data: dict) -> Participant:
        """Adiciona participante com disponibilidades em uma transação"""
        # Buscar survey
        survey = self.uow.surveys.get_by_token(survey_token)
        if not survey:
            raise ValueError("Survey não encontrada")
        
        # Verificar se participante já existe
        existing_participant = self.uow.participants.get_by_survey_and_email(
            survey.id, participant_data['email']
        )
        
        if existing_participant:
            # Atualizar disponibilidades
            existing_participant.set_availability_dates(set(participant_data['availability_dates']))
            self.uow.participants.update(existing_participant)
            return existing_participant
        else:
            # Criar novo participante
            participant = Participant(
                name=ParticipantName(participant_data['name']),
                email=Email(participant_data['email']),
                survey=survey,
                is_admin=survey.is_admin_participant(Email(participant_data['email']))
            )
            
            participant.set_availability_dates(set(participant_data['availability_dates']))
            
            self.uow.participants.add(participant)
            return participant 