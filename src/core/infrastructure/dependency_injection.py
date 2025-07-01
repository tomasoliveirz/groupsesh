"""
Dependency Injection Container - Plug and Play Architecture
=========================================================

Container de injeção de dependência que permite configuração
plug-and-play de todos os componentes da aplicação.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional, Callable
from dataclasses import dataclass
import logging

from ..domain.entities import Survey, Participant
from ..domain.services import SurveyValidationService, SurveyAnalysisService, SurveyStatisticsService
from ..application.unit_of_work import UnitOfWork, SurveyUnitOfWork, UnitOfWorkFactory
from ..application.command_handlers import (
    CreateSurveyCommandHandler, JoinSurveyCommandHandler,
    UpdateParticipantAvailabilityCommandHandler, ExtendSurveyExpirationCommandHandler,
    DeactivateSurveyCommandHandler
)
from ..application.query_handlers import (
    GetSurveyQueryHandler, GetSurveyDashboardQueryHandler,
    GetParticipantResponseQueryHandler, GetSurveyStatisticsQueryHandler
)
from ..application.application_service import SurveyApplicationService
from ..interfaces import (
    SurveyRepository, ParticipantRepository, AvailabilityRepository,
    EmailService, TokenService, PasswordService, OAuthService,
    TranslationService, EventBus, Logger
)


@dataclass
class ServiceRegistration:
    """Registro de serviço no container"""
    service_type: Type
    implementation: Any
    singleton: bool = True
    factory: Optional[Callable] = None


class DependencyContainer:
    """Container de injeção de dependência"""
    
    def __init__(self):
        self._services: Dict[str, ServiceRegistration] = {}
        self._singletons: Dict[str, Any] = {}
        self._logger = logging.getLogger(__name__)
    
    def register(self, service_type: Type, implementation: Any, singleton: bool = True) -> None:
        """Registra um serviço no container"""
        service_name = service_type.__name__
        self._services[service_name] = ServiceRegistration(
            service_type=service_type,
            implementation=implementation,
            singleton=singleton
        )
        self._logger.debug(f"Serviço registrado: {service_name}")
    
    def register_factory(self, service_type: Type, factory: Callable, singleton: bool = True) -> None:
        """Registra um serviço usando factory function"""
        service_name = service_type.__name__
        self._services[service_name] = ServiceRegistration(
            service_type=service_type,
            implementation=None,
            singleton=singleton,
            factory=factory
        )
        self._logger.debug(f"Factory registrada: {service_name}")
    
    def resolve(self, service_type: Type) -> Any:
        """Resolve uma dependência"""
        service_name = service_type.__name__
        
        if service_name not in self._services:
            raise ValueError(f"Serviço não registrado: {service_name}")
        
        registration = self._services[service_name]
        
        # Se é singleton e já foi instanciado, retorna a instância
        if registration.singleton and service_name in self._singletons:
            return self._singletons[service_name]
        
        # Criar instância
        if registration.factory:
            instance = registration.factory(self)
        else:
            instance = self._create_instance(registration.implementation)
        
        # Se é singleton, armazena a instância
        if registration.singleton:
            self._singletons[service_name] = instance
        
        return instance
    
    def _create_instance(self, implementation: Any) -> Any:
        """Cria instância de uma implementação"""
        if isinstance(implementation, type):
            # É uma classe, precisa de injeção de dependência
            return self._inject_dependencies(implementation)
        else:
            # É uma instância já criada
            return implementation
    
    def _inject_dependencies(self, cls: Type) -> Any:
        """Injeta dependências em uma classe"""
        import inspect
        
        # Obter assinatura do construtor
        sig = inspect.signature(cls.__init__)
        params = {}
        
        # Resolver cada parâmetro
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue
            
            # Verificar se tem annotation de tipo
            if param.annotation != inspect.Parameter.empty:
                try:
                    params[param_name] = self.resolve(param.annotation)
                except ValueError as e:
                    if param.default == inspect.Parameter.empty:
                        raise ValueError(f"Não foi possível resolver dependência {param_name} para {cls.__name__}: {e}")
                    # Se tem valor padrão, usa ele
                    params[param_name] = param.default
            else:
                # Se não tem annotation, usa valor padrão se existir
                if param.default != inspect.Parameter.empty:
                    params[param_name] = param.default
                else:
                    raise ValueError(f"Parâmetro {param_name} em {cls.__name__} não tem tipo definido")
        
        return cls(**params)
    
    def register_default_services(self) -> None:
        """Registra serviços padrão da aplicação"""
        # Registrar serviços de domínio
        self.register(SurveyValidationService, SurveyValidationService())
        self.register(SurveyAnalysisService, SurveyAnalysisService())
        self.register(SurveyStatisticsService, SurveyStatisticsService())
        
        # Registrar Unit of Work Factory
        self.register_factory(UnitOfWorkFactory, self._create_uow_factory)
        
        # Registrar Command Handlers
        self.register_factory(CreateSurveyCommandHandler, self._create_create_survey_handler)
        self.register_factory(JoinSurveyCommandHandler, self._create_join_survey_handler)
        self.register_factory(UpdateParticipantAvailabilityCommandHandler, self._create_update_availability_handler)
        self.register_factory(ExtendSurveyExpirationCommandHandler, self._create_extend_expiration_handler)
        self.register_factory(DeactivateSurveyCommandHandler, self._create_deactivate_survey_handler)
        
        # Registrar Query Handlers
        self.register_factory(GetSurveyQueryHandler, self._create_get_survey_handler)
        self.register_factory(GetSurveyDashboardQueryHandler, self._create_get_dashboard_handler)
        self.register_factory(GetParticipantResponseQueryHandler, self._create_get_participant_response_handler)
        self.register_factory(GetSurveyStatisticsQueryHandler, self._create_get_statistics_handler)
        
        # Registrar Application Service
        self.register_factory(SurveyApplicationService, self._create_application_service)
    
    def _create_uow_factory(self, container: 'DependencyContainer') -> UnitOfWorkFactory:
        """Factory para UnitOfWorkFactory"""
        survey_repo = container.resolve(SurveyRepository)
        participant_repo = container.resolve(ParticipantRepository)
        availability_repo = container.resolve(AvailabilityRepository)
        return UnitOfWorkFactory(survey_repo, participant_repo, availability_repo)
    
    def _create_create_survey_handler(self, container: 'DependencyContainer') -> CreateSurveyCommandHandler:
        """Factory para CreateSurveyCommandHandler"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        validation_service = container.resolve(SurveyValidationService)
        return CreateSurveyCommandHandler(uow_factory, validation_service)
    
    def _create_join_survey_handler(self, container: 'DependencyContainer') -> JoinSurveyCommandHandler:
        """Factory para JoinSurveyCommandHandler"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        validation_service = container.resolve(SurveyValidationService)
        return JoinSurveyCommandHandler(uow_factory, validation_service)
    
    def _create_update_availability_handler(self, container: 'DependencyContainer') -> UpdateParticipantAvailabilityCommandHandler:
        """Factory para UpdateParticipantAvailabilityCommandHandler"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        validation_service = container.resolve(SurveyValidationService)
        return UpdateParticipantAvailabilityCommandHandler(uow_factory, validation_service)
    
    def _create_extend_expiration_handler(self, container: 'DependencyContainer') -> ExtendSurveyExpirationCommandHandler:
        """Factory para ExtendSurveyExpirationCommandHandler"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        return ExtendSurveyExpirationCommandHandler(uow_factory)
    
    def _create_deactivate_survey_handler(self, container: 'DependencyContainer') -> DeactivateSurveyCommandHandler:
        """Factory para DeactivateSurveyCommandHandler"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        return DeactivateSurveyCommandHandler(uow_factory)
    
    def _create_get_survey_handler(self, container: 'DependencyContainer') -> GetSurveyQueryHandler:
        """Factory para GetSurveyQueryHandler"""
        survey_repo = container.resolve(SurveyRepository)
        return GetSurveyQueryHandler(survey_repo)
    
    def _create_get_dashboard_handler(self, container: 'DependencyContainer') -> GetSurveyDashboardQueryHandler:
        """Factory para GetSurveyDashboardQueryHandler"""
        survey_repo = container.resolve(SurveyRepository)
        participant_repo = container.resolve(ParticipantRepository)
        analysis_service = container.resolve(SurveyAnalysisService)
        statistics_service = container.resolve(SurveyStatisticsService)
        return GetSurveyDashboardQueryHandler(survey_repo, participant_repo, analysis_service, statistics_service)
    
    def _create_get_participant_response_handler(self, container: 'DependencyContainer') -> GetParticipantResponseQueryHandler:
        """Factory para GetParticipantResponseQueryHandler"""
        survey_repo = container.resolve(SurveyRepository)
        participant_repo = container.resolve(ParticipantRepository)
        return GetParticipantResponseQueryHandler(survey_repo, participant_repo)
    
    def _create_get_statistics_handler(self, container: 'DependencyContainer') -> GetSurveyStatisticsQueryHandler:
        """Factory para GetSurveyStatisticsQueryHandler"""
        survey_repo = container.resolve(SurveyRepository)
        statistics_service = container.resolve(SurveyStatisticsService)
        return GetSurveyStatisticsQueryHandler(survey_repo, statistics_service)
    
    def _create_application_service(self, container: 'DependencyContainer') -> SurveyApplicationService:
        """Factory para SurveyApplicationService"""
        uow_factory = container.resolve(UnitOfWorkFactory)
        validation_service = container.resolve(SurveyValidationService)
        analysis_service = container.resolve(SurveyAnalysisService)
        statistics_service = container.resolve(SurveyStatisticsService)
        
        create_handler = container.resolve(CreateSurveyCommandHandler)
        join_handler = container.resolve(JoinSurveyCommandHandler)
        update_handler = container.resolve(UpdateParticipantAvailabilityCommandHandler)
        extend_handler = container.resolve(ExtendSurveyExpirationCommandHandler)
        deactivate_handler = container.resolve(DeactivateSurveyCommandHandler)
        
        get_survey_handler = container.resolve(GetSurveyQueryHandler)
        get_dashboard_handler = container.resolve(GetSurveyDashboardQueryHandler)
        get_participant_response_handler = container.resolve(GetParticipantResponseQueryHandler)
        get_statistics_handler = container.resolve(GetSurveyStatisticsQueryHandler)
        
        return SurveyApplicationService(
            uow_factory, validation_service, analysis_service, statistics_service,
            create_handler, join_handler, update_handler, extend_handler, deactivate_handler,
            get_survey_handler, get_dashboard_handler, get_participant_response_handler, get_statistics_handler
        )


class ServiceLocator:
    """Service Locator para acesso global aos serviços"""
    
    _container: Optional[DependencyContainer] = None
    
    @classmethod
    def set_container(cls, container: DependencyContainer) -> None:
        """Define o container global"""
        cls._container = container
    
    @classmethod
    def get_container(cls) -> DependencyContainer:
        """Obtém o container global"""
        if cls._container is None:
            raise RuntimeError("Container não foi configurado. Chame set_container() primeiro.")
        return cls._container
    
    @classmethod
    def resolve(cls, service_type: Type) -> Any:
        """Resolve uma dependência usando o container global"""
        return cls.get_container().resolve(service_type)


# Decorator para injeção automática
def inject(service_type: Type):
    """Decorator para injeção automática de dependência"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            service = ServiceLocator.resolve(service_type)
            return func(service, *args, **kwargs)
        return wrapper
    return decorator


# Exemplo de uso em controllers
class SurveyController:
    """Controller com injeção automática de dependência"""
    
    @inject(CreateSurveyCommandHandler)
    def create_survey(self, handler: CreateSurveyCommandHandler, data: dict):
        """Cria nova survey"""
        command = CreateSurveyCommand(**data)
        return handler.handle(command)
    
    @inject(GetSurveyDashboardQueryHandler)
    def get_dashboard(self, handler: GetSurveyDashboardQueryHandler, survey_token: str):
        """Obtém dados do dashboard"""
        query = GetSurveyDashboardQuery(survey_token=survey_token)
        return handler.handle(query)


# Configuração padrão do container
def configure_container() -> DependencyContainer:
    """Configura o container com todas as dependências padrão"""
    container = DependencyContainer()
    
    # Registrar serviços padrão
    container.register_default_services()
    
    # Configurar como container global
    ServiceLocator.set_container(container)
    
    return container 