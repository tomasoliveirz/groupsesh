"""
Domain Services - Serviços de Domínio
====================================

Serviços de domínio que encapsulam regras de negócio complexas
que não pertencem a uma única entidade.
"""

from abc import ABC, abstractmethod
from datetime import datetime, date, timedelta
from typing import List, Dict, Set, Optional, Tuple
from dataclasses import dataclass

from .entities import Survey, Participant, Email, SurveyTitle, ParticipantName


@dataclass
class AvailabilityAnalysis:
    """Resultado da análise de disponibilidade"""
    total_participants: int
    available_participants: int
    availability_percentage: float
    most_popular_dates: List[Tuple[date, int]]
    least_popular_dates: List[Tuple[date, int]]
    date_distribution: Dict[date, int]


@dataclass
class SurveyRecommendation:
    """Recomendação de data para survey"""
    recommended_date: date
    participant_count: int
    confidence_score: float
    alternative_dates: List[Tuple[date, int]]
    reasoning: str


class SurveyAnalysisService:
    """Serviço para análise de surveys e disponibilidades"""
    
    def analyze_survey_availability(self, survey: Survey) -> AvailabilityAnalysis:
        """Analisa a disponibilidade geral de uma survey"""
        participants = list(survey.participants)
        total_participants = len(participants)
        
        if total_participants == 0:
            return AvailabilityAnalysis(
                total_participants=0,
                available_participants=0,
                availability_percentage=0.0,
                most_popular_dates=[],
                least_popular_dates=[],
                date_distribution={}
            )
        
        # Coletar todas as datas disponíveis
        date_counts: Dict[date, int] = {}
        available_participants = 0
        
        for participant in participants:
            if participant.has_any_availability():
                available_participants += 1
                for available_date in participant.availability_dates:
                    date_counts[available_date] = date_counts.get(available_date, 0) + 1
        
        # Calcular estatísticas
        availability_percentage = (available_participants / total_participants) * 100
        
        # Ordenar datas por popularidade
        sorted_dates = sorted(date_counts.items(), key=lambda x: x[1], reverse=True)
        most_popular_dates = sorted_dates[:5]  # Top 5
        least_popular_dates = sorted_dates[-5:] if len(sorted_dates) >= 5 else sorted_dates
        
        return AvailabilityAnalysis(
            total_participants=total_participants,
            available_participants=available_participants,
            availability_percentage=availability_percentage,
            most_popular_dates=most_popular_dates,
            least_popular_dates=least_popular_dates,
            date_distribution=date_counts
        )
    
    def recommend_best_date(self, survey: Survey, min_participants: int = 2) -> Optional[SurveyRecommendation]:
        """Recomenda a melhor data para realizar a survey"""
        analysis = self.analyze_survey_availability(survey)
        
        if not analysis.most_popular_dates:
            return None
        
        # Encontrar a data com mais participantes que atende ao mínimo
        for recommended_date, participant_count in analysis.most_popular_dates:
            if participant_count >= min_participants:
                # Calcular score de confiança baseado na porcentagem de participantes
                confidence_score = min(participant_count / analysis.total_participants * 100, 100.0)
                
                # Encontrar datas alternativas
                alternative_dates = [
                    (date, count) for date, count in analysis.most_popular_dates
                    if date != recommended_date and count >= min_participants
                ][:3]  # Top 3 alternativas
                
                # Gerar reasoning
                reasoning = self._generate_recommendation_reasoning(
                    recommended_date, participant_count, analysis.total_participants
                )
                
                return SurveyRecommendation(
                    recommended_date=recommended_date,
                    participant_count=participant_count,
                    confidence_score=confidence_score,
                    alternative_dates=alternative_dates,
                    reasoning=reasoning
                )
        
        return None
    
    def find_optimal_time_range(self, survey: Survey, duration_days: int = 1) -> Optional[Tuple[date, date]]:
        """Encontra o melhor período de tempo para a survey"""
        analysis = self.analyze_survey_availability(survey)
        
        if not analysis.date_distribution:
            return None
        
        # Agrupar datas consecutivas
        sorted_dates = sorted(analysis.date_distribution.keys())
        best_range = None
        best_score = 0
        
        for i in range(len(sorted_dates) - duration_days + 1):
            start_date = sorted_dates[i]
            end_date = sorted_dates[i + duration_days - 1]
            
            # Verificar se as datas são consecutivas
            expected_dates = [
                start_date + timedelta(days=j) for j in range(duration_days)
            ]
            
            if all(date in analysis.date_distribution for date in expected_dates):
                # Calcular score baseado na média de participantes
                total_participants = sum(
                    analysis.date_distribution[date] for date in expected_dates
                )
                average_participants = total_participants / duration_days
                
                if average_participants > best_score:
                    best_score = average_participants
                    best_range = (start_date, end_date)
        
        return best_range
    
    def _generate_recommendation_reasoning(self, date: date, participant_count: int, total_participants: int) -> str:
        """Gera explicação para a recomendação"""
        percentage = (participant_count / total_participants) * 100
        
        if percentage >= 80:
            return f"Excelente escolha! {participant_count} de {total_participants} participantes ({percentage:.1f}%) estão disponíveis."
        elif percentage >= 60:
            return f"Boa opção! {participant_count} de {total_participants} participantes ({percentage:.1f}%) estão disponíveis."
        elif percentage >= 40:
            return f"Opção viável. {participant_count} de {total_participants} participantes ({percentage:.1f}%) estão disponíveis."
        else:
            return f"Baixa participação. Apenas {participant_count} de {total_participants} participantes ({percentage:.1f}%) estão disponíveis."


class SurveyValidationService:
    """Serviço para validação de surveys e participantes"""
    
    def validate_survey_creation(self, title: str, admin_email: str, admin_name: str) -> List[str]:
        """Valida dados para criação de survey"""
        errors = []
        
        # Validar título
        if not title or len(title.strip()) < 3:
            errors.append("Título deve ter pelo menos 3 caracteres")
        elif len(title.strip()) > 255:
            errors.append("Título deve ter no máximo 255 caracteres")
        
        # Validar email
        if not admin_email or '@' not in admin_email:
            errors.append("Email do administrador é obrigatório e deve ser válido")
        
        # Validar nome
        if not admin_name or len(admin_name.strip()) < 2:
            errors.append("Nome do administrador deve ter pelo menos 2 caracteres")
        elif len(admin_name.strip()) > 100:
            errors.append("Nome do administrador deve ter no máximo 100 caracteres")
        
        return errors
    
    def validate_participant_data(self, name: str, email: str, availability_dates: Set[date]) -> List[str]:
        """Valida dados de participante"""
        errors = []
        
        # Validar nome
        if not name or len(name.strip()) < 2:
            errors.append("Nome deve ter pelo menos 2 caracteres")
        elif len(name.strip()) > 100:
            errors.append("Nome deve ter no máximo 100 caracteres")
        
        # Validar email
        if not email or '@' not in email:
            errors.append("Email é obrigatório e deve ser válido")
        
        # Validar datas
        if not availability_dates:
            errors.append("Pelo menos uma data deve ser selecionada")
        else:
            today = date.today()
            for target_date in availability_dates:
                if target_date < today:
                    errors.append(f"Não é possível selecionar datas passadas: {target_date}")
        
        return errors
    
    def can_participate_in_survey(self, survey: Survey, email: Email) -> Tuple[bool, str]:
        """Verifica se um participante pode participar da survey"""
        if survey.is_expired:
            return False, "Survey expirada"
        
        if not survey.is_active:
            return False, "Survey inativa"
        
        # Verificar se já participou
        existing_participant = next(
            (p for p in survey.participants if p.email == email), None
        )
        
        if existing_participant:
            return True, "Participante já existe - pode editar disponibilidade"
        
        return True, "Pode participar"


class SurveyNotificationService:
    """Serviço para notificações relacionadas a surveys"""
    
    def __init__(self, email_service, notification_service):
        self.email_service = email_service
        self.notification_service = notification_service
    
    def notify_survey_created(self, survey: Survey, admin_email: str) -> None:
        """Notifica criação de nova survey"""
        # Enviar email de confirmação para o administrador
        self.email_service.send_survey_created_confirmation(
            email=admin_email,
            survey_title=str(survey.title),
            survey_token=str(survey.token),
            admin_url=f"/dashboard/{survey.token}",
            participant_url=f"/survey/{survey.token}"
        )
    
    def notify_participant_joined(self, survey: Survey, participant: Participant) -> None:
        """Notifica quando um participante se junta"""
        # Notificar administrador
        self.email_service.send_participant_joined_notification(
            email=str(survey.admin_email),
            survey_title=str(survey.title),
            participant_name=str(participant.name),
            participant_email=str(participant.email)
        )
        
        # Notificar participante
        self.email_service.send_participation_confirmation(
            email=str(participant.email),
            participant_name=str(participant.name),
            survey_title=str(survey.title),
            survey_url=f"/survey/{survey.token}"
        )
    
    def notify_survey_expiring_soon(self, survey: Survey, days_remaining: int) -> None:
        """Notifica que a survey está expirando em breve"""
        # Notificar administrador
        self.email_service.send_survey_expiring_notification(
            email=str(survey.admin_email),
            survey_title=str(survey.title),
            days_remaining=days_remaining,
            survey_url=f"/dashboard/{survey.token}"
        )
        
        # Notificar participantes que ainda não responderam
        for participant in survey.participants:
            if not participant.has_any_availability():
                self.email_service.send_reminder_to_participant(
                    email=str(participant.email),
                    participant_name=str(participant.name),
                    survey_title=str(survey.title),
                    survey_url=f"/survey/{survey.token}",
                    days_remaining=days_remaining
                )


class SurveyStatisticsService:
    """Serviço para estatísticas e métricas de surveys"""
    
    def calculate_survey_statistics(self, survey: Survey) -> Dict[str, any]:
        """Calcula estatísticas completas da survey"""
        participants = list(survey.participants)
        total_participants = len(participants)
        
        if total_participants == 0:
            return {
                'total_participants': 0,
                'responded_participants': 0,
                'response_rate': 0.0,
                'total_availability_entries': 0,
                'average_availability_per_participant': 0.0,
                'most_available_participant': None,
                'least_available_participant': None,
                'date_with_most_participants': None,
                'date_with_least_participants': None
            }
        
        # Calcular métricas básicas
        responded_participants = sum(1 for p in participants if p.has_any_availability())
        response_rate = (responded_participants / total_participants) * 100
        
        # Calcular disponibilidades
        total_availability_entries = sum(p.get_availability_count() for p in participants)
        average_availability_per_participant = total_availability_entries / total_participants
        
        # Encontrar participantes com mais/menos disponibilidade
        participants_with_availability = [p for p in participants if p.has_any_availability()]
        
        if participants_with_availability:
            most_available = max(participants_with_availability, key=lambda p: p.get_availability_count())
            least_available = min(participants_with_availability, key=lambda p: p.get_availability_count())
        else:
            most_available = least_available = None
        
        # Calcular datas mais/menos populares
        date_counts = {}
        for participant in participants:
            for available_date in participant.availability_dates:
                date_counts[available_date] = date_counts.get(available_date, 0) + 1
        
        if date_counts:
            date_with_most = max(date_counts.items(), key=lambda x: x[1])
            date_with_least = min(date_counts.items(), key=lambda x: x[1])
        else:
            date_with_most = date_with_least = None
        
        return {
            'total_participants': total_participants,
            'responded_participants': responded_participants,
            'response_rate': response_rate,
            'total_availability_entries': total_availability_entries,
            'average_availability_per_participant': average_availability_per_participant,
            'most_available_participant': {
                'name': str(most_available.name),
                'email': str(most_available.email),
                'availability_count': most_available.get_availability_count()
            } if most_available else None,
            'least_available_participant': {
                'name': str(least_available.name),
                'email': str(least_available.email),
                'availability_count': least_available.get_availability_count()
            } if least_available else None,
            'date_with_most_participants': {
                'date': date_with_most[0].isoformat(),
                'participant_count': date_with_most[1]
            } if date_with_most else None,
            'date_with_least_participants': {
                'date': date_with_least[0].isoformat(),
                'participant_count': date_with_least[1]
            } if date_with_least else None
        } 