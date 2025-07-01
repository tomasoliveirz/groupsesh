"""
Domain Entities - Entidades de Domínio Rico
==========================================

Entidades de domínio que encapsulam regras de negócio e comportamento,
seguindo princípios de Domain-Driven Design (DDD).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from typing import List, Set, Optional, Dict, Any
from uuid import uuid4
import re


@dataclass
class Email:
    """Value Object para email com validação"""
    value: str
    
    def __post_init__(self):
        if not self._is_valid_email(self.value):
            raise ValueError(f"Email inválido: {self.value}")
    
    @staticmethod
    def _is_valid_email(email: str) -> bool:
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def __str__(self) -> str:
        return self.value.lower()
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Email):
            return False
        return self.value.lower() == other.value.lower()
    
    def __hash__(self) -> int:
        return hash(self.value.lower())


@dataclass
class SurveyToken:
    """Value Object para token de survey com geração segura"""
    value: str = field(default_factory=lambda: str(uuid4()))
    
    def __post_init__(self):
        if not self._is_valid_token(self.value):
            raise ValueError(f"Token inválido: {self.value}")
    
    @staticmethod
    def _is_valid_token(token: str) -> bool:
        # UUID v4 format validation
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
        return bool(re.match(pattern, token.lower()))
    
    def __str__(self) -> str:
        return self.value


@dataclass
class SurveyTitle:
    """Value Object para título de survey com validação"""
    value: str
    
    def __post_init__(self):
        if not self._is_valid_title(self.value):
            raise ValueError(f"Título inválido: {self.value}")
    
    @staticmethod
    def _is_valid_title(title: str) -> bool:
        return 3 <= len(title.strip()) <= 255
    
    def __str__(self) -> str:
        return self.value.strip()


@dataclass
class ParticipantName:
    """Value Object para nome de participante"""
    value: str
    
    def __post_init__(self):
        if not self._is_valid_name(self.value):
            raise ValueError(f"Nome inválido: {self.value}")
    
    @staticmethod
    def _is_valid_name(name: str) -> bool:
        return 2 <= len(name.strip()) <= 100
    
    def __str__(self) -> str:
        return self.value.strip()


class Survey:
    """Entidade de domínio para Survey com comportamento rico"""
    
    def __init__(
        self,
        title: SurveyTitle,
        admin_email: Email,
        admin_name: ParticipantName,
        description: Optional[str] = None,
        creator_id: Optional[int] = None,
        token: Optional[SurveyToken] = None,
        expires_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        survey_id: Optional[int] = None
    ):
        self._id = survey_id
        self._title = title
        self._description = description
        self._admin_email = admin_email
        self._admin_name = admin_name
        self._creator_id = creator_id
        self._token = token or SurveyToken()
        self._expires_at = expires_at or (datetime.utcnow() + timedelta(days=30))
        self._created_at = created_at or datetime.utcnow()
        self._is_active = True
        self._participants: Set['Participant'] = set()
        
        # Domain Events
        self._domain_events: List['DomainEvent'] = []
    
    # Properties
    @property
    def id(self) -> Optional[int]:
        return self._id
    
    @property
    def title(self) -> SurveyTitle:
        return self._title
    
    @property
    def description(self) -> Optional[str]:
        return self._description
    
    @property
    def admin_email(self) -> Email:
        return self._admin_email
    
    @property
    def admin_name(self) -> ParticipantName:
        return self._admin_name
    
    @property
    def token(self) -> SurveyToken:
        return self._token
    
    @property
    def expires_at(self) -> datetime:
        return self._expires_at
    
    @property
    def created_at(self) -> datetime:
        return self._created_at
    
    @property
    def is_active(self) -> bool:
        return self._is_active
    
    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() > self._expires_at
    
    @property
    def participants(self) -> Set['Participant']:
        return self._participants.copy()
    
    @property
    def domain_events(self) -> List['DomainEvent']:
        return self._domain_events.copy()
    
    # Business Logic Methods
    def add_participant(self, participant: 'Participant') -> None:
        """Adiciona participante à survey"""
        if self.is_expired:
            raise ValueError("Não é possível adicionar participantes a uma survey expirada")
        
        if participant in self._participants:
            raise ValueError("Participante já existe na survey")
        
        self._participants.add(participant)
        self._add_domain_event(SurveyParticipantAddedEvent(self, participant))
    
    def remove_participant(self, participant: 'Participant') -> None:
        """Remove participante da survey"""
        if participant in self._participants:
            self._participants.remove(participant)
            self._add_domain_event(SurveyParticipantRemovedEvent(self, participant))
    
    def extend_expiration(self, days: int) -> None:
        """Estende a data de expiração da survey"""
        if days <= 0:
            raise ValueError("Dias deve ser maior que zero")
        
        self._expires_at = self._expires_at + timedelta(days=days)
        self._add_domain_event(SurveyExpirationExtendedEvent(self, days))
    
    def deactivate(self) -> None:
        """Desativa a survey"""
        if not self._is_active:
            raise ValueError("Survey já está desativada")
        
        self._is_active = False
        self._add_domain_event(SurveyDeactivatedEvent(self))
    
    def get_participants_by_date(self, target_date: date) -> List['Participant']:
        """Retorna participantes disponíveis em uma data específica"""
        return [
            participant for participant in self._participants
            if participant.is_available_on(target_date)
        ]
    
    def get_most_popular_dates(self, limit: int = 5) -> List[tuple[date, int]]:
        """Retorna as datas mais populares com contagem de participantes"""
        date_counts: Dict[date, int] = {}
        
        for participant in self._participants:
            for available_date in participant.availability_dates:
                date_counts[available_date] = date_counts.get(available_date, 0) + 1
        
        # Ordenar por contagem decrescente
        sorted_dates = sorted(date_counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_dates[:limit]
    
    def is_admin_participant(self, email: Email) -> bool:
        """Verifica se um email pertence ao administrador"""
        return self._admin_email == email
    
    def _add_domain_event(self, event: 'DomainEvent') -> None:
        """Adiciona evento de domínio"""
        self._domain_events.append(event)
    
    def clear_domain_events(self) -> None:
        """Limpa eventos de domínio (chamado após persistência)"""
        self._domain_events.clear()


class Participant:
    """Entidade de domínio para Participant com comportamento rico"""
    
    def __init__(
        self,
        name: ParticipantName,
        email: Email,
        survey: Survey,
        is_admin: bool = False,
        user_id: Optional[int] = None,
        participant_id: Optional[int] = None,
        created_at: Optional[datetime] = None
    ):
        self._id = participant_id
        self._name = name
        self._email = email
        self._survey = survey
        self._is_admin = is_admin
        self._user_id = user_id
        self._created_at = created_at or datetime.utcnow()
        self._availability_dates: Set[date] = set()
        
        # Domain Events
        self._domain_events: List['DomainEvent'] = []
    
    # Properties
    @property
    def id(self) -> Optional[int]:
        return self._id
    
    @property
    def name(self) -> ParticipantName:
        return self._name
    
    @property
    def email(self) -> Email:
        return self._email
    
    @property
    def survey(self) -> Survey:
        return self._survey
    
    @property
    def is_admin(self) -> bool:
        return self._is_admin
    
    @property
    def user_id(self) -> Optional[int]:
        return self._user_id
    
    @property
    def created_at(self) -> datetime:
        return self._created_at
    
    @property
    def availability_dates(self) -> Set[date]:
        return self._availability_dates.copy()
    
    @property
    def domain_events(self) -> List['DomainEvent']:
        return self._domain_events.copy()
    
    # Business Logic Methods
    def add_availability(self, target_date: date) -> None:
        """Adiciona disponibilidade para uma data"""
        if target_date < date.today():
            raise ValueError("Não é possível adicionar disponibilidade para datas passadas")
        
        if target_date in self._availability_dates:
            raise ValueError("Disponibilidade já existe para esta data")
        
        self._availability_dates.add(target_date)
        self._add_domain_event(ParticipantAvailabilityAddedEvent(self, target_date))
    
    def remove_availability(self, target_date: date) -> None:
        """Remove disponibilidade para uma data"""
        if target_date in self._availability_dates:
            self._availability_dates.remove(target_date)
            self._add_domain_event(ParticipantAvailabilityRemovedEvent(self, target_date))
    
    def set_availability_dates(self, dates: Set[date]) -> None:
        """Define todas as disponibilidades de uma vez"""
        # Validar datas
        for target_date in dates:
            if target_date < date.today():
                raise ValueError(f"Não é possível adicionar disponibilidade para data passada: {target_date}")
        
        old_dates = self._availability_dates.copy()
        self._availability_dates = dates.copy()
        
        # Gerar eventos para mudanças
        added_dates = dates - old_dates
        removed_dates = old_dates - dates
        
        for added_date in added_dates:
            self._add_domain_event(ParticipantAvailabilityAddedEvent(self, added_date))
        
        for removed_date in removed_dates:
            self._add_domain_event(ParticipantAvailabilityRemovedEvent(self, removed_date))
    
    def is_available_on(self, target_date: date) -> bool:
        """Verifica se está disponível em uma data específica"""
        return target_date in self._availability_dates
    
    def get_availability_count(self) -> int:
        """Retorna o número de datas disponíveis"""
        return len(self._availability_dates)
    
    def has_any_availability(self) -> bool:
        """Verifica se tem alguma disponibilidade"""
        return len(self._availability_dates) > 0
    
    def _add_domain_event(self, event: 'DomainEvent') -> None:
        """Adiciona evento de domínio"""
        self._domain_events.append(event)
    
    def clear_domain_events(self) -> None:
        """Limpa eventos de domínio (chamado após persistência)"""
        self._domain_events.clear()


# Domain Events
class DomainEvent(ABC):
    """Classe base para eventos de domínio"""
    
    def __init__(self, occurred_on: Optional[datetime] = None):
        self.occurred_on = occurred_on or datetime.utcnow()


class SurveyParticipantAddedEvent(DomainEvent):
    def __init__(self, survey: Survey, participant: Participant):
        super().__init__()
        self.survey = survey
        self.participant = participant


class SurveyParticipantRemovedEvent(DomainEvent):
    def __init__(self, survey: Survey, participant: Participant):
        super().__init__()
        self.survey = survey
        self.participant = participant


class SurveyExpirationExtendedEvent(DomainEvent):
    def __init__(self, survey: Survey, days_extended: int):
        super().__init__()
        self.survey = survey
        self.days_extended = days_extended


class SurveyDeactivatedEvent(DomainEvent):
    def __init__(self, survey: Survey):
        super().__init__()
        self.survey = survey


class ParticipantAvailabilityAddedEvent(DomainEvent):
    def __init__(self, participant: Participant, date: date):
        super().__init__()
        self.participant = participant
        self.date = date


class ParticipantAvailabilityRemovedEvent(DomainEvent):
    def __init__(self, participant: Participant, date: date):
        super().__init__()
        self.participant = participant
        self.date = date 