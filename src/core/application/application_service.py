"""
Application Service - Orquestrador Principal
===========================================

Serviço de aplicação que orquestra todos os casos de uso da aplicação,
seguindo princípios SOLID e garantindo transações ACID.
"""

from typing import Dict, Any, List, Optional, Set
from datetime import date, datetime
from dataclasses import dataclass

from ..domain.entities import Survey, Participant, Email, SurveyTitle, ParticipantName
from ..domain.services import SurveyValidationService, SurveyAnalysisService, SurveyStatisticsService
from .command_handlers import (
    CreateSurveyCommand, CreateSurveyResult,
    JoinSurveyCommand, JoinSurveyResult,
    UpdateParticipantAvailabilityCommand,
    ExtendSurveyExpirationCommand,
    DeactivateSurveyCommand,
    CreateSurveyCommandHandler, JoinSurveyCommandHandler,
    UpdateParticipantAvailabilityCommandHandler,
    ExtendSurveyExpirationCommandHandler,
    DeactivateSurveyCommandHandler
)
from .query_handlers import (
    GetSurveyQuery, GetSurveyDashboardQuery, GetParticipantResponseQuery,
    GetSurveyStatisticsQuery, GetSurveyRecommendationsQuery,
    GetSurveyQueryHandler, GetSurveyDashboardQueryHandler,
    GetParticipantResponseQueryHandler, GetSurveyStatisticsQueryHandler
)
from .unit_of_work import UnitOfWorkFactory


@dataclass
class CreateSurveyRequest:
    """Request para criação de survey"""
    title: str
    description: Optional[str]
    admin_email: str
    admin_name: str
    creator_id: Optional[int] = None
    admin_availability_dates: Optional[Set[date]] = None


@dataclass
class JoinSurveyRequest:
    """Request para participação em survey"""
    survey_token: str
    participant_name: str
    participant_email: str
    availability_dates: Set[date]
    user_id: Optional[int] = None


@dataclass
class UpdateAvailabilityRequest:
    """Request para atualização de disponibilidade"""
    survey_token: str
    participant_email: str
    availability_dates: Set[date]


@dataclass
class SurveyResponse:
    """Response padrão para operações de survey"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None


class SurveyApplicationService:
    """Serviço de aplicação principal para surveys"""
    
    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        validation_service: SurveyValidationService,
        analysis_service: SurveyAnalysisService,
        statistics_service: SurveyStatisticsService,
        create_survey_handler: CreateSurveyCommandHandler,
        join_survey_handler: JoinSurveyCommandHandler,
        update_availability_handler: UpdateParticipantAvailabilityCommandHandler,
        extend_expiration_handler: ExtendSurveyExpirationCommandHandler,
        deactivate_survey_handler: DeactivateSurveyCommandHandler,
        get_survey_handler: GetSurveyQueryHandler,
        get_dashboard_handler: GetSurveyDashboardQueryHandler,
        get_participant_response_handler: GetParticipantResponseQueryHandler,
        get_statistics_handler: GetSurveyStatisticsQueryHandler
    ):
        self.uow_factory = uow_factory
        self.validation_service = validation_service
        self.analysis_service = analysis_service
        self.statistics_service = statistics_service
        self.create_survey_handler = create_survey_handler
        self.join_survey_handler = join_survey_handler
        self.update_availability_handler = update_availability_handler
        self.extend_expiration_handler = extend_expiration_handler
        self.deactivate_survey_handler = deactivate_survey_handler
        self.get_survey_handler = get_survey_handler
        self.get_dashboard_handler = get_dashboard_handler
        self.get_participant_response_handler = get_participant_response_handler
        self.get_statistics_handler = get_statistics_handler
    
    def create_survey(self, request: CreateSurveyRequest) -> SurveyResponse:
        """Cria uma nova survey com participação do admin"""
        try:
            command = CreateSurveyCommand(
                title=request.title,
                description=request.description,
                admin_email=request.admin_email,
                admin_name=request.admin_name,
                creator_id=request.creator_id,
                admin_availability_dates=request.admin_availability_dates
            )
            
            result = self.create_survey_handler.handle(command)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={
                        'survey_id': result.survey_id,
                        'survey_token': result.survey_token,
                        'admin_url': result.admin_url,
                        'participant_url': result.participant_url
                    }
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao criar survey: {str(e)}",
                errors=[str(e)]
            )
    
    def join_survey(self, request: JoinSurveyRequest) -> SurveyResponse:
        """Participa de uma survey existente"""
        try:
            command = JoinSurveyCommand(
                survey_token=request.survey_token,
                participant_name=request.participant_name,
                participant_email=request.participant_email,
                availability_dates=request.availability_dates,
                user_id=request.user_id
            )
            
            result = self.join_survey_handler.handle(command)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={
                        'participant_id': result.participant_id,
                        'is_admin': result.is_admin,
                        'is_update': result.is_update
                    }
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao participar da survey: {str(e)}",
                errors=[str(e)]
            )
    
    def update_participant_availability(self, request: UpdateAvailabilityRequest) -> SurveyResponse:
        """Atualiza disponibilidade de um participante"""
        try:
            command = UpdateParticipantAvailabilityCommand(
                survey_token=request.survey_token,
                participant_email=request.participant_email,
                availability_dates=request.availability_dates
            )
            
            result = self.update_availability_handler.handle(command)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao atualizar disponibilidade: {str(e)}",
                errors=[str(e)]
            )
    
    def extend_survey_expiration(self, survey_token: str, days: int) -> SurveyResponse:
        """Estende a expiração de uma survey"""
        try:
            command = ExtendSurveyExpirationCommand(
                survey_token=survey_token,
                days_to_extend=days
            )
            
            result = self.extend_expiration_handler.handle(command)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao estender expiração: {str(e)}",
                errors=[str(e)]
            )
    
    def deactivate_survey(self, survey_token: str) -> SurveyResponse:
        """Desativa uma survey"""
        try:
            command = DeactivateSurveyCommand(survey_token=survey_token)
            
            result = self.deactivate_survey_handler.handle(command)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao desativar survey: {str(e)}",
                errors=[str(e)]
            )
    
    def get_survey(self, survey_token: str) -> SurveyResponse:
        """Obtém dados básicos de uma survey"""
        try:
            query = GetSurveyQuery(survey_token=survey_token)
            result = self.get_survey_handler.handle(query)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={'survey': result.survey_dto}
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao buscar survey: {str(e)}",
                errors=[str(e)]
            )
    
    def get_survey_dashboard(self, survey_token: str) -> SurveyResponse:
        """Obtém dados completos do dashboard"""
        try:
            query = GetSurveyDashboardQuery(survey_token=survey_token)
            result = self.get_dashboard_handler.handle(query)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={'dashboard': result.dashboard_data}
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao carregar dashboard: {str(e)}",
                errors=[str(e)]
            )
    
    def get_participant_response(self, survey_token: str, participant_email: str) -> SurveyResponse:
        """Obtém resposta de um participante específico"""
        try:
            query = GetParticipantResponseQuery(
                survey_token=survey_token,
                participant_email=participant_email
            )
            result = self.get_participant_response_handler.handle(query)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={
                        'participant': result.participant,
                        'is_admin': result.is_admin
                    }
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao buscar resposta: {str(e)}",
                errors=[str(e)]
            )
    
    def get_survey_statistics(self, survey_token: str) -> SurveyResponse:
        """Obtém estatísticas de uma survey"""
        try:
            query = GetSurveyStatisticsQuery(survey_token=survey_token)
            result = self.get_statistics_handler.handle(query)
            
            if result.success:
                return SurveyResponse(
                    success=True,
                    message=result.message,
                    data={'statistics': result.statistics}
                )
            else:
                return SurveyResponse(
                    success=False,
                    message=result.message,
                    errors=result.errors
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao calcular estatísticas: {str(e)}",
                errors=[str(e)]
            )
    
    def get_survey_recommendations(self, survey_token: str, min_participants: int = 2) -> SurveyResponse:
        """Obtém recomendações para uma survey"""
        try:
            # Buscar survey
            survey_result = self.get_survey(survey_token)
            if not survey_result.success:
                return survey_result
            
            # Buscar dashboard para análise
            dashboard_result = self.get_survey_dashboard(survey_token)
            if not dashboard_result.success:
                return dashboard_result
            
            # Extrair recomendações do dashboard
            dashboard_data = dashboard_result.data['dashboard']
            recommendations = dashboard_data.recommendations
            
            if recommendations:
                return SurveyResponse(
                    success=True,
                    message="Recomendações calculadas com sucesso",
                    data={'recommendations': recommendations}
                )
            else:
                return SurveyResponse(
                    success=True,
                    message="Nenhuma recomendação disponível",
                    data={'recommendations': None}
                )
                
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao calcular recomendações: {str(e)}",
                errors=[str(e)]
            )
    
    def export_survey_data(self, survey_token: str, format: str = 'csv') -> SurveyResponse:
        """Exporta dados da survey em diferentes formatos"""
        try:
            # Buscar dados do dashboard
            dashboard_result = self.get_survey_dashboard(survey_token)
            if not dashboard_result.success:
                return dashboard_result
            
            dashboard_data = dashboard_result.data['dashboard']
            
            # Gerar dados de exportação
            export_data = self._generate_export_data(dashboard_data, format)
            
            return SurveyResponse(
                success=True,
                message=f"Dados exportados em formato {format.upper()}",
                data={'export': export_data}
            )
            
        except Exception as e:
            return SurveyResponse(
                success=False,
                message=f"Erro interno ao exportar dados: {str(e)}",
                errors=[str(e)]
            )
    
    def _generate_export_data(self, dashboard_data: Any, format: str) -> Dict[str, Any]:
        """Gera dados de exportação no formato especificado"""
        if format.lower() == 'csv':
            return self._generate_csv_data(dashboard_data)
        elif format.lower() == 'json':
            return self._generate_json_data(dashboard_data)
        else:
            raise ValueError(f"Formato de exportação não suportado: {format}")
    
    def _generate_csv_data(self, dashboard_data: Any) -> Dict[str, Any]:
        """Gera dados CSV para exportação"""
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(['Nome', 'Email', 'Admin', 'Datas Disponíveis', 'Total Datas'])
        
        # Dados dos participantes
        for participant in dashboard_data.participants:
            dates_str = ', '.join(participant.availability_dates)
            writer.writerow([
                participant.name,
                participant.email,
                'Sim' if participant.is_admin else 'Não',
                dates_str,
                participant.availability_count
            ])
        
        return {
            'content': output.getvalue(),
            'filename': f"survey_{dashboard_data.survey.token}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            'content_type': 'text/csv'
        }
    
    def _generate_json_data(self, dashboard_data: Any) -> Dict[str, Any]:
        """Gera dados JSON para exportação"""
        import json
        
        json_data = {
            'survey': {
                'title': dashboard_data.survey.title,
                'description': dashboard_data.survey.description,
                'admin_name': dashboard_data.survey.admin_name,
                'admin_email': dashboard_data.survey.admin_email,
                'created_at': dashboard_data.survey.created_at,
                'expires_at': dashboard_data.survey.expires_at,
                'is_expired': dashboard_data.survey.is_expired
            },
            'participants': [
                {
                    'name': p.name,
                    'email': p.email,
                    'is_admin': p.is_admin,
                    'created_at': p.created_at,
                    'availability_dates': p.availability_dates,
                    'availability_count': p.availability_count
                }
                for p in dashboard_data.participants
            ],
            'statistics': dashboard_data.statistics,
            'availability_analysis': dashboard_data.availability_analysis,
            'exported_at': datetime.now().isoformat()
        }
        
        return {
            'content': json.dumps(json_data, indent=2, ensure_ascii=False),
            'filename': f"survey_{dashboard_data.survey.token}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            'content_type': 'application/json'
        } 