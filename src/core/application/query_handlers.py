"""
Query Handlers - Implementação CQRS para Queries
===============================================

Handlers de queries que implementam operações de leitura
seguindo o padrão Command Query Responsibility Segregation (CQRS).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from datetime import date

from ..domain.entities import Survey, Participant
from ..domain.services import SurveyAnalysisService, SurveyStatisticsService


# Query Objects
@dataclass
class GetSurveyQuery:
    """Query para buscar survey por token"""
    survey_token: str


@dataclass
class GetSurveyDashboardQuery:
    """Query para buscar dados completos do dashboard"""
    survey_token: str


@dataclass
class GetParticipantResponseQuery:
    """Query para buscar resposta de participante"""
    survey_token: str
    participant_email: str


@dataclass
class GetSurveyParticipantsQuery:
    """Query para buscar participantes de survey"""
    survey_token: str


@dataclass
class GetSurveyAvailabilityQuery:
    """Query para buscar disponibilidades de survey"""
    survey_token: str


@dataclass
class GetSurveyStatisticsQuery:
    """Query para buscar estatísticas de survey"""
    survey_token: str


@dataclass
class GetSurveyRecommendationsQuery:
    """Query para buscar recomendações de survey"""
    survey_token: str
    min_participants: int = 2


# Query Results
@dataclass
class QueryResult:
    """Resultado base de query"""
    success: bool
    message: str
    errors: List[str] = None


@dataclass
class SurveyDTO:
    """DTO para dados de survey"""
    id: int
    token: str
    title: str
    description: Optional[str]
    admin_email: str
    admin_name: str
    created_at: str
    expires_at: str
    is_expired: bool
    is_active: bool
    creator_id: Optional[int] = None


@dataclass
class ParticipantDTO:
    """DTO para dados de participante"""
    id: int
    name: str
    email: str
    created_at: str
    is_admin: bool
    availability_dates: List[str]
    availability_count: int


@dataclass
class DashboardDataDTO:
    """DTO para dados completos do dashboard"""
    survey: SurveyDTO
    participants: List[ParticipantDTO]
    availability_analysis: Dict[str, Any]
    statistics: Dict[str, Any]
    recommendations: Optional[Dict[str, Any]] = None


@dataclass
class AvailabilityDataDTO:
    """DTO para dados de disponibilidade"""
    date_distribution: Dict[str, int]
    most_popular_dates: List[Dict[str, Any]]
    least_popular_dates: List[Dict[str, Any]]
    total_participants: int
    available_participants: int
    availability_percentage: float


@dataclass
class StatisticsDTO:
    """DTO para estatísticas"""
    total_participants: int
    responded_participants: int
    response_rate: float
    total_availability_entries: int
    average_availability_per_participant: float
    most_available_participant: Optional[Dict[str, Any]]
    least_available_participant: Optional[Dict[str, Any]]
    date_with_most_participants: Optional[Dict[str, Any]]
    date_with_least_participants: Optional[Dict[str, Any]]


# Query Handlers
class QueryHandler(ABC):
    """Interface base para query handlers"""
    
    @abstractmethod
    def handle(self, query) -> QueryResult:
        """Executa a query"""
        pass


class GetSurveyQueryHandler(QueryHandler):
    """Handler para buscar survey por token"""
    
    def __init__(self, survey_repository):
        self.survey_repository = survey_repository
    
    def handle(self, query: GetSurveyQuery) -> QueryResult:
        """Executa query de busca de survey"""
        try:
            survey = self.survey_repository.get_by_token(query.survey_token)
            
            if not survey:
                return QueryResult(
                    success=False,
                    message="Survey não encontrada",
                    errors=["Token inválido"]
                )
            
            survey_dto = SurveyDTO(
                id=survey.id,
                token=str(survey.token),
                title=str(survey.title),
                description=survey.description,
                admin_email=str(survey.admin_email),
                admin_name=str(survey.admin_name),
                created_at=survey.created_at.isoformat(),
                expires_at=survey.expires_at.isoformat(),
                is_expired=survey.is_expired,
                is_active=survey.is_active,
                creator_id=survey.creator_id
            )
            
            return QueryResult(
                success=True,
                message="Survey encontrada",
                survey_dto=survey_dto
            )
            
        except Exception as e:
            return QueryResult(
                success=False,
                message=f"Erro ao buscar survey: {str(e)}",
                errors=[str(e)]
            )


class GetSurveyDashboardQueryHandler(QueryHandler):
    """Handler para buscar dados completos do dashboard"""
    
    def __init__(self, survey_repository, participant_repository, analysis_service: SurveyAnalysisService, statistics_service: SurveyStatisticsService):
        self.survey_repository = survey_repository
        self.participant_repository = participant_repository
        self.analysis_service = analysis_service
        self.statistics_service = statistics_service
    
    def handle(self, query: GetSurveyDashboardQuery) -> QueryResult:
        """Executa query de dashboard completo"""
        try:
            # Buscar survey
            survey = self.survey_repository.get_by_token(query.survey_token)
            if not survey:
                return QueryResult(
                    success=False,
                    message="Survey não encontrada",
                    errors=["Token inválido"]
                )
            
            # Buscar participantes
            participants = self.participant_repository.get_by_survey(survey.id)
            
            # Converter para DTOs
            survey_dto = SurveyDTO(
                id=survey.id,
                token=str(survey.token),
                title=str(survey.title),
                description=survey.description,
                admin_email=str(survey.admin_email),
                admin_name=str(survey.admin_name),
                created_at=survey.created_at.isoformat(),
                expires_at=survey.expires_at.isoformat(),
                is_expired=survey.is_expired,
                is_active=survey.is_active,
                creator_id=survey.creator_id
            )
            
            participant_dtos = []
            for participant in participants:
                participant_dto = ParticipantDTO(
                    id=participant.id,
                    name=str(participant.name),
                    email=str(participant.email),
                    created_at=participant.created_at.isoformat(),
                    is_admin=participant.is_admin,
                    availability_dates=[date.isoformat() for date in participant.availability_dates],
                    availability_count=participant.get_availability_count()
                )
                participant_dtos.append(participant_dto)
            
            # Análise de disponibilidade
            analysis = self.analysis_service.analyze_survey_availability(survey)
            availability_analysis = {
                'total_participants': analysis.total_participants,
                'available_participants': analysis.available_participants,
                'availability_percentage': analysis.availability_percentage,
                'most_popular_dates': [
                    {'date': date.isoformat(), 'count': count}
                    for date, count in analysis.most_popular_dates
                ],
                'least_popular_dates': [
                    {'date': date.isoformat(), 'count': count}
                    for date, count in analysis.least_popular_dates
                ],
                'date_distribution': {
                    date.isoformat(): count
                    for date, count in analysis.date_distribution.items()
                }
            }
            
            # Estatísticas
            statistics = self.statistics_service.calculate_survey_statistics(survey)
            
            # Recomendações
            recommendation = self.analysis_service.recommend_best_date(survey)
            recommendations = None
            if recommendation:
                recommendations = {
                    'recommended_date': recommendation.recommended_date.isoformat(),
                    'participant_count': recommendation.participant_count,
                    'confidence_score': recommendation.confidence_score,
                    'alternative_dates': [
                        {'date': date.isoformat(), 'count': count}
                        for date, count in recommendation.alternative_dates
                    ],
                    'reasoning': recommendation.reasoning
                }
            
            dashboard_data = DashboardDataDTO(
                survey=survey_dto,
                participants=participant_dtos,
                availability_analysis=availability_analysis,
                statistics=statistics,
                recommendations=recommendations
            )
            
            return QueryResult(
                success=True,
                message="Dados do dashboard carregados com sucesso",
                dashboard_data=dashboard_data
            )
            
        except Exception as e:
            return QueryResult(
                success=False,
                message=f"Erro ao carregar dashboard: {str(e)}",
                errors=[str(e)]
            )


class GetParticipantResponseQueryHandler(QueryHandler):
    """Handler para buscar resposta de participante"""
    
    def __init__(self, survey_repository, participant_repository):
        self.survey_repository = survey_repository
        self.participant_repository = participant_repository
    
    def handle(self, query: GetParticipantResponseQuery) -> QueryResult:
        """Executa query de resposta de participante"""
        try:
            # Buscar survey
            survey = self.survey_repository.get_by_token(query.survey_token)
            if not survey:
                return QueryResult(
                    success=False,
                    message="Survey não encontrada",
                    errors=["Token inválido"]
                )
            
            # Buscar participante
            participant = self.participant_repository.get_by_survey_and_email(
                survey.id, query.participant_email
            )
            
            if not participant:
                return QueryResult(
                    success=True,
                    message="Participante não encontrado",
                    participant=None,
                    is_admin=False
                )
            
            participant_dto = ParticipantDTO(
                id=participant.id,
                name=str(participant.name),
                email=str(participant.email),
                created_at=participant.created_at.isoformat(),
                is_admin=participant.is_admin,
                availability_dates=[date.isoformat() for date in participant.availability_dates],
                availability_count=participant.get_availability_count()
            )
            
            is_admin = survey.is_admin_participant(participant.email)
            
            return QueryResult(
                success=True,
                message="Resposta do participante encontrada",
                participant=participant_dto,
                is_admin=is_admin
            )
            
        except Exception as e:
            return QueryResult(
                success=False,
                message=f"Erro ao buscar resposta: {str(e)}",
                errors=[str(e)]
            )


class GetSurveyStatisticsQueryHandler(QueryHandler):
    """Handler para buscar estatísticas de survey"""
    
    def __init__(self, survey_repository, statistics_service: SurveyStatisticsService):
        self.survey_repository = survey_repository
        self.statistics_service = statistics_service
    
    def handle(self, query: GetSurveyStatisticsQuery) -> QueryResult:
        """Executa query de estatísticas"""
        try:
            # Buscar survey
            survey = self.survey_repository.get_by_token(query.survey_token)
            if not survey:
                return QueryResult(
                    success=False,
                    message="Survey não encontrada",
                    errors=["Token inválido"]
                )
            
            # Calcular estatísticas
            statistics = self.statistics_service.calculate_survey_statistics(survey)
            
            statistics_dto = StatisticsDTO(
                total_participants=statistics['total_participants'],
                responded_participants=statistics['responded_participants'],
                response_rate=statistics['response_rate'],
                total_availability_entries=statistics['total_availability_entries'],
                average_availability_per_participant=statistics['average_availability_per_participant'],
                most_available_participant=statistics['most_available_participant'],
                least_available_participant=statistics['least_available_participant'],
                date_with_most_participants=statistics['date_with_most_participants'],
                date_with_least_participants=statistics['date_with_least_participants']
            )
            
            return QueryResult(
                success=True,
                message="Estatísticas calculadas com sucesso",
                statistics=statistics_dto
            )
            
        except Exception as e:
            return QueryResult(
                success=False,
                message=f"Erro ao calcular estatísticas: {str(e)}",
                errors=[str(e)]
            ) 