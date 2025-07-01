"""
Interfaces Principais - Princípio de Inversão de Dependência
==========================================================

Definição das interfaces que estabelecem contratos entre as camadas
da aplicação, permitindo inversão de dependência e testabilidade.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Protocol
from datetime import datetime, date
from dataclasses import dataclass


@dataclass
class UserDTO:
    """Data Transfer Object para usuários"""
    id: Optional[int]
    email: str
    name: str
    is_verified: bool
    created_at: Optional[datetime]
    profile_picture: Optional[str]
    has_password: bool
    has_google: bool


@dataclass
class SurveyDTO:
    """Data Transfer Object para pesquisas"""
    id: Optional[int]
    token: str
    title: str
    description: Optional[str]
    admin_email: str
    admin_name: str
    created_at: Optional[datetime]
    expires_at: datetime
    is_expired: bool
    is_active: bool
    creator_id: Optional[int]


@dataclass
class ParticipantDTO:
    """Data Transfer Object para participantes"""
    id: Optional[int]
    survey_id: int
    user_id: Optional[int]
    name: str
    email: str
    created_at: Optional[datetime]
    is_admin: bool


@dataclass
class AvailabilityDTO:
    """Data Transfer Object para disponibilidades"""
    id: Optional[int]
    participant_id: int
    available_date: date


class UserRepository(ABC):
    """Interface para repositório de usuários"""
    
    @abstractmethod
    def create(self, user_data: Dict[str, Any]) -> UserDTO:
        """Cria um novo usuário"""
        pass
    
    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[UserDTO]:
        """Busca usuário por ID"""
        pass
    
    @abstractmethod
    def get_by_email(self, email: str) -> Optional[UserDTO]:
        """Busca usuário por email"""
        pass
    
    @abstractmethod
    def get_by_google_id(self, google_id: str) -> Optional[UserDTO]:
        """Busca usuário por Google ID"""
        pass
    
    @abstractmethod
    def update(self, user_id: int, user_data: Dict[str, Any]) -> Optional[UserDTO]:
        """Atualiza um usuário"""
        pass
    
    @abstractmethod
    def verify_account(self, user_id: int, token: str) -> bool:
        """Verifica conta do usuário"""
        pass
    
    @abstractmethod
    def reset_password(self, user_id: int, token: str, new_password: str) -> bool:
        """Redefine senha do usuário"""
        pass


class SurveyRepository(ABC):
    """Interface para repositório de pesquisas"""
    
    @abstractmethod
    def create(self, survey_data: Dict[str, Any]) -> SurveyDTO:
        """Cria uma nova pesquisa"""
        pass
    
    @abstractmethod
    def get_by_id(self, survey_id: int) -> Optional[SurveyDTO]:
        """Busca pesquisa por ID"""
        pass
    
    @abstractmethod
    def get_by_token(self, token: str) -> Optional[SurveyDTO]:
        """Busca pesquisa por token"""
        pass
    
    @abstractmethod
    def get_by_creator(self, creator_id: int) -> List[SurveyDTO]:
        """Busca pesquisas por criador"""
        pass
    
    @abstractmethod
    def update(self, survey_id: int, survey_data: Dict[str, Any]) -> Optional[SurveyDTO]:
        """Atualiza uma pesquisa"""
        pass
    
    @abstractmethod
    def delete(self, survey_id: int) -> bool:
        """Deleta uma pesquisa"""
        pass


class ParticipantRepository(ABC):
    """Interface para repositório de participantes"""
    
    @abstractmethod
    def create(self, participant_data: Dict[str, Any]) -> ParticipantDTO:
        """Cria um novo participante"""
        pass
    
    @abstractmethod
    def get_by_id(self, participant_id: int) -> Optional[ParticipantDTO]:
        """Busca participante por ID"""
        pass
    
    @abstractmethod
    def get_by_survey_and_email(self, survey_id: int, email: str) -> Optional[ParticipantDTO]:
        """Busca participante por pesquisa e email"""
        pass
    
    @abstractmethod
    def get_by_survey(self, survey_id: int) -> List[ParticipantDTO]:
        """Busca participantes por pesquisa"""
        pass
    
    @abstractmethod
    def update(self, participant_id: int, participant_data: Dict[str, Any]) -> Optional[ParticipantDTO]:
        """Atualiza um participante"""
        pass


class AvailabilityRepository(ABC):
    """Interface para repositório de disponibilidades"""
    
    @abstractmethod
    def create(self, availability_data: Dict[str, Any]) -> AvailabilityDTO:
        """Cria uma nova disponibilidade"""
        pass
    
    @abstractmethod
    def get_by_participant(self, participant_id: int) -> List[AvailabilityDTO]:
        """Busca disponibilidades por participante"""
        pass
    
    @abstractmethod
    def delete_by_participant(self, participant_id: int) -> bool:
        """Deleta todas as disponibilidades de um participante"""
        pass


class EmailService(ABC):
    """Interface para serviço de email"""
    
    @abstractmethod
    def send_verification_email(self, email: str, token: str, name: str) -> bool:
        """Envia email de verificação"""
        pass
    
    @abstractmethod
    def send_reset_password_email(self, email: str, token: str, name: str) -> bool:
        """Envia email de redefinição de senha"""
        pass
    
    @abstractmethod
    def send_survey_invitation(self, email: str, survey_title: str, survey_url: str) -> bool:
        """Envia convite para pesquisa"""
        pass


class TokenService(ABC):
    """Interface para serviço de tokens"""
    
    @abstractmethod
    def generate_verification_token(self) -> str:
        """Gera token de verificação"""
        pass
    
    @abstractmethod
    def generate_reset_token(self) -> str:
        """Gera token de redefinição"""
        pass
    
    @abstractmethod
    def generate_survey_token(self) -> str:
        """Gera token de pesquisa"""
        pass
    
    @abstractmethod
    def generate_admin_token(self, survey_id: int, email: str) -> str:
        """Gera token de administrador"""
        pass


class PasswordService(ABC):
    """Interface para serviço de senhas"""
    
    @abstractmethod
    def hash_password(self, password: str) -> str:
        """Gera hash da senha"""
        pass
    
    @abstractmethod
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verifica senha"""
        pass


class OAuthService(ABC):
    """Interface para serviço OAuth"""
    
    @abstractmethod
    def get_authorization_url(self) -> str:
        """Retorna URL de autorização"""
        pass
    
    @abstractmethod
    def exchange_code_for_token(self, code: str) -> Optional[Dict[str, Any]]:
        """Troca código por token"""
        pass
    
    @abstractmethod
    def get_user_info(self, token: str) -> Optional[Dict[str, Any]]:
        """Obtém informações do usuário"""
        pass


class TranslationService(ABC):
    """Interface para serviço de tradução"""
    
    @abstractmethod
    def get_text(self, key: str, **kwargs) -> str:
        """Obtém texto traduzido"""
        pass
    
    @abstractmethod
    def get_current_language(self) -> str:
        """Obtém idioma atual"""
        pass
    
    @abstractmethod
    def set_language(self, language: str) -> None:
        """Define idioma"""
        pass


class EventBus(ABC):
    """Interface para barramento de eventos"""
    
    @abstractmethod
    def publish(self, event_type: str, event_data: Dict[str, Any]) -> None:
        """Publica um evento"""
        pass
    
    @abstractmethod
    def subscribe(self, event_type: str, handler: callable) -> None:
        """Inscreve um handler para um tipo de evento"""
        pass


class Logger(ABC):
    """Interface para sistema de logging"""
    
    @abstractmethod
    def info(self, message: str, **kwargs) -> None:
        """Log de informação"""
        pass
    
    @abstractmethod
    def error(self, message: str, **kwargs) -> None:
        """Log de erro"""
        pass
    
    @abstractmethod
    def warning(self, message: str, **kwargs) -> None:
        """Log de aviso"""
        pass
    
    @abstractmethod
    def debug(self, message: str, **kwargs) -> None:
        """Log de debug"""
        pass 