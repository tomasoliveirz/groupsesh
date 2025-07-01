"""
Sistema de Exceções Customizadas
===============================

Definição de exceções específicas da aplicação para melhor tratamento
de erros e separação de responsabilidades.
"""

from typing import Optional, Dict, Any


class GroupSeshException(Exception):
    """Exceção base para todas as exceções da aplicação"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}


class ValidationError(GroupSeshException):
    """Exceção para erros de validação"""
    pass


class AuthenticationError(GroupSeshException):
    """Exceção para erros de autenticação"""
    pass


class AuthorizationError(GroupSeshException):
    """Exceção para erros de autorização"""
    pass


class NotFoundError(GroupSeshException):
    """Exceção para recursos não encontrados"""
    pass


class DatabaseError(GroupSeshException):
    """Exceção para erros de banco de dados"""
    pass


class EmailError(GroupSeshException):
    """Exceção para erros de envio de email"""
    pass


class OAuthError(GroupSeshException):
    """Exceção para erros de OAuth"""
    pass


class TokenError(GroupSeshException):
    """Exceção para erros de token"""
    pass


class ConfigurationError(GroupSeshException):
    """Exceção para erros de configuração"""
    pass


class ServiceUnavailableError(GroupSeshException):
    """Exceção para serviços indisponíveis"""
    pass


class RateLimitError(GroupSeshException):
    """Exceção para limite de taxa excedido"""
    pass


class SurveyExpiredError(GroupSeshException):
    """Exceção para pesquisa expirada"""
    pass


class ParticipantAlreadyExistsError(GroupSeshException):
    """Exceção para participante já existente"""
    pass


class InvalidTokenError(GroupSeshException):
    """Exceção para token inválido"""
    pass


class EmailAlreadyVerifiedError(GroupSeshException):
    """Exceção para email já verificado"""
    pass


class PasswordResetExpiredError(GroupSeshException):
    """Exceção para redefinição de senha expirada"""
    pass 