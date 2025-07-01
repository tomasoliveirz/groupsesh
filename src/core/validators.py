"""
Sistema de Validação Centralizado
================================

Validações centralizadas para toda a aplicação, seguindo o princípio
de responsabilidade única (SRP).
"""

import re
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from email_validator import validate_email, EmailNotValidError

from .exceptions import ValidationError


class BaseValidator:
    """Classe base para validadores"""
    
    def __init__(self):
        self.errors: List[str] = []
    
    def add_error(self, message: str) -> None:
        """Adiciona um erro à lista de erros"""
        self.errors.append(message)
    
    def has_errors(self) -> bool:
        """Verifica se há erros"""
        return len(self.errors) > 0
    
    def get_errors(self) -> List[str]:
        """Retorna a lista de erros"""
        return self.errors.copy()
    
    def clear_errors(self) -> None:
        """Limpa a lista de erros"""
        self.errors.clear()


class EmailValidator(BaseValidator):
    """Validador para emails"""
    
    def validate(self, email: str, field_name: str = "email") -> bool:
        """Valida um email"""
        if not email:
            self.add_error(f"{field_name} é obrigatório")
            return False
        
        try:
            validate_email(email)
            return True
        except EmailNotValidError as e:
            self.add_error(f"{field_name} inválido: {str(e)}")
            return False


class PasswordValidator(BaseValidator):
    """Validador para senhas"""
    
    def __init__(self, min_length: int = 8, require_uppercase: bool = True, 
                 require_lowercase: bool = True, require_digit: bool = True):
        super().__init__()
        self.min_length = min_length
        self.require_uppercase = require_uppercase
        self.require_lowercase = require_lowercase
        self.require_digit = require_digit
    
    def validate(self, password: str, field_name: str = "password") -> bool:
        """Valida uma senha"""
        if not password:
            self.add_error(f"{field_name} é obrigatório")
            return False
        
        if len(password) < self.min_length:
            self.add_error(f"{field_name} deve ter pelo menos {self.min_length} caracteres")
            return False
        
        if self.require_uppercase and not re.search(r'[A-Z]', password):
            self.add_error(f"{field_name} deve conter pelo menos uma letra maiúscula")
            return False
        
        if self.require_lowercase and not re.search(r'[a-z]', password):
            self.add_error(f"{field_name} deve conter pelo menos uma letra minúscula")
            return False
        
        if self.require_digit and not re.search(r'\d', password):
            self.add_error(f"{field_name} deve conter pelo menos um número")
            return False
        
        return True


class NameValidator(BaseValidator):
    """Validador para nomes"""
    
    def __init__(self, min_length: int = 2, max_length: int = 255):
        super().__init__()
        self.min_length = min_length
        self.max_length = max_length
    
    def validate(self, name: str, field_name: str = "name") -> bool:
        """Valida um nome"""
        if not name:
            self.add_error(f"{field_name} é obrigatório")
            return False
        
        if len(name) < self.min_length:
            self.add_error(f"{field_name} deve ter pelo menos {self.min_length} caracteres")
            return False
        
        if len(name) > self.max_length:
            self.add_error(f"{field_name} deve ter no máximo {self.max_length} caracteres")
            return False
        
        # Verifica se contém apenas letras, espaços e caracteres especiais comuns
        if not re.match(r'^[a-zA-ZÀ-ÿ\s\-\'\.]+$', name):
            self.add_error(f"{field_name} contém caracteres inválidos")
            return False
        
        return True


class SurveyValidator(BaseValidator):
    """Validador para pesquisas"""
    
    def validate_create(self, data: Dict[str, Any]) -> bool:
        """Valida dados para criação de pesquisa"""
        required_fields = ['title', 'admin_email', 'admin_name', 'expires_at']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida título
        if len(data['title']) > 255:
            self.add_error("Título deve ter no máximo 255 caracteres")
        
        # Valida email do administrador
        email_validator = EmailValidator()
        if not email_validator.validate(data['admin_email'], "admin_email"):
            self.errors.extend(email_validator.get_errors())
        
        # Valida nome do administrador
        name_validator = NameValidator()
        if not name_validator.validate(data['admin_name'], "admin_name"):
            self.errors.extend(name_validator.get_errors())
        
        # Valida data de expiração
        try:
            if isinstance(data['expires_at'], str):
                expires_at = datetime.fromisoformat(data['expires_at'].replace('Z', '+00:00'))
            else:
                expires_at = data['expires_at']
            
            if expires_at <= datetime.utcnow():
                self.add_error("Data de expiração deve ser no futuro")
        except (ValueError, TypeError):
            self.add_error("Data de expiração inválida")
        
        return not self.has_errors()


class ParticipantValidator(BaseValidator):
    """Validador para participantes"""
    
    def validate_join(self, data: Dict[str, Any]) -> bool:
        """Valida dados para participação em pesquisa"""
        required_fields = ['name', 'email']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida nome
        name_validator = NameValidator()
        if not name_validator.validate(data['name'], "name"):
            self.errors.extend(name_validator.get_errors())
        
        # Valida email
        email_validator = EmailValidator()
        if not email_validator.validate(data['email'], "email"):
            self.errors.extend(email_validator.get_errors())
        
        return not self.has_errors()


class AvailabilityValidator(BaseValidator):
    """Validador para disponibilidades"""
    
    def validate_dates(self, dates: List[str], field_name: str = "dates") -> bool:
        """Valida lista de datas"""
        if not dates:
            self.add_error(f"{field_name} é obrigatório")
            return False
        
        if not isinstance(dates, list):
            self.add_error(f"{field_name} deve ser uma lista")
            return False
        
        valid_dates = []
        for date_str in dates:
            try:
                parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                if parsed_date < date.today():
                    self.add_error(f"Data {date_str} não pode ser no passado")
                else:
                    valid_dates.append(parsed_date)
            except ValueError:
                self.add_error(f"Data {date_str} está em formato inválido")
        
        return not self.has_errors()


class TokenValidator(BaseValidator):
    """Validador para tokens"""
    
    def validate_verification_token(self, token: str) -> bool:
        """Valida token de verificação"""
        if not token:
            self.add_error("Token é obrigatório")
            return False
        
        if len(token) < 32:
            self.add_error("Token inválido")
            return False
        
        return True
    
    def validate_reset_token(self, token: str) -> bool:
        """Valida token de redefinição"""
        return self.validate_verification_token(token)
    
    def validate_survey_token(self, token: str) -> bool:
        """Valida token de pesquisa"""
        if not token:
            self.add_error("Token da pesquisa é obrigatório")
            return False
        
        # Verifica se é um UUID válido
        uuid_pattern = re.compile(
            r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
            re.IGNORECASE
        )
        
        if not uuid_pattern.match(token):
            self.add_error("Token da pesquisa inválido")
            return False
        
        return True


class UserValidator(BaseValidator):
    """Validador para usuários"""
    
    def validate_registration(self, data: Dict[str, Any]) -> bool:
        """Valida dados para registro de usuário"""
        required_fields = ['email', 'name', 'password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida email
        email_validator = EmailValidator()
        if not email_validator.validate(data['email'], "email"):
            self.errors.extend(email_validator.get_errors())
        
        # Valida nome
        name_validator = NameValidator()
        if not name_validator.validate(data['name'], "name"):
            self.errors.extend(name_validator.get_errors())
        
        # Valida senha
        password_validator = PasswordValidator()
        if not password_validator.validate(data['password'], "password"):
            self.errors.extend(password_validator.get_errors())
        
        return not self.has_errors()
    
    def validate_login(self, data: Dict[str, Any]) -> bool:
        """Valida dados para login"""
        required_fields = ['email', 'password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida email
        email_validator = EmailValidator()
        if not email_validator.validate(data['email'], "email"):
            self.errors.extend(email_validator.get_errors())
        
        return not self.has_errors()
    
    def validate_password_reset(self, data: Dict[str, Any]) -> bool:
        """Valida dados para redefinição de senha"""
        required_fields = ['email']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida email
        email_validator = EmailValidator()
        if not email_validator.validate(data['email'], "email"):
            self.errors.extend(email_validator.get_errors())
        
        return not self.has_errors()
    
    def validate_new_password(self, data: Dict[str, Any]) -> bool:
        """Valida nova senha para redefinição"""
        required_fields = ['token', 'new_password']
        
        for field in required_fields:
            if field not in data or not data[field]:
                self.add_error(f"{field} é obrigatório")
        
        if self.has_errors():
            return False
        
        # Valida token
        token_validator = TokenValidator()
        if not token_validator.validate_reset_token(data['token']):
            self.errors.extend(token_validator.get_errors())
        
        # Valida nova senha
        password_validator = PasswordValidator()
        if not password_validator.validate(data['new_password'], "new_password"):
            self.errors.extend(password_validator.get_errors())
        
        return not self.has_errors() 