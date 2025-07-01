"""
Survey Repository - Implementação do Repositório de Pesquisas
===========================================================

Implementação concreta do SurveyRepository usando SQLAlchemy.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime

from src.core.interfaces import SurveyRepository, SurveyDTO
from src.infrastructure.database.models import Survey
from src.infrastructure.database import db
from src.core.exceptions import NotFoundError, DatabaseError, SurveyExpiredError


class SQLAlchemySurveyRepository(SurveyRepository):
    """Implementação do SurveyRepository usando SQLAlchemy"""
    
    def create(self, survey_data: Dict[str, Any]) -> SurveyDTO:
        """Cria uma nova pesquisa"""
        try:
            survey = Survey(
                title=survey_data['title'],
                description=survey_data.get('description'),
                admin_email=survey_data['admin_email'],
                admin_name=survey_data['admin_name'],
                expires_at=survey_data['expires_at'],
                creator_id=survey_data.get('creator_id')
            )
            
            db.session.add(survey)
            db.session.commit()
            
            return self._to_dto(survey)
        except Exception as e:
            db.session.rollback()
            raise DatabaseError(f"Erro ao criar pesquisa: {str(e)}")
    
    def get_by_id(self, survey_id: int) -> Optional[SurveyDTO]:
        """Busca pesquisa por ID"""
        try:
            survey = Survey.query.get(survey_id)
            return self._to_dto(survey) if survey else None
        except Exception as e:
            raise DatabaseError(f"Erro ao buscar pesquisa por ID: {str(e)}")
    
    def get_by_token(self, token: str) -> Optional[SurveyDTO]:
        """Busca pesquisa por token"""
        try:
            survey = Survey.get_by_token(token)
            if survey and survey.is_expired:
                raise SurveyExpiredError("Pesquisa expirada")
            return self._to_dto(survey) if survey else None
        except SurveyExpiredError:
            raise
        except Exception as e:
            raise DatabaseError(f"Erro ao buscar pesquisa por token: {str(e)}")
    
    def get_by_creator(self, creator_id: int) -> List[SurveyDTO]:
        """Busca pesquisas por criador"""
        try:
            surveys = Survey.get_active_by_creator(creator_id)
            return [self._to_dto(survey) for survey in surveys]
        except Exception as e:
            raise DatabaseError(f"Erro ao buscar pesquisas por criador: {str(e)}")
    
    def update(self, survey_id: int, survey_data: Dict[str, Any]) -> Optional[SurveyDTO]:
        """Atualiza uma pesquisa"""
        try:
            survey = Survey.query.get(survey_id)
            if not survey:
                raise NotFoundError(f"Pesquisa com ID {survey_id} não encontrada")
            
            # Atualiza campos permitidos
            allowed_fields = ['title', 'description', 'admin_name', 'expires_at', 'is_active']
            for field in allowed_fields:
                if field in survey_data:
                    setattr(survey, field, survey_data[field])
            
            db.session.commit()
            return self._to_dto(survey)
        except NotFoundError:
            raise
        except Exception as e:
            db.session.rollback()
            raise DatabaseError(f"Erro ao atualizar pesquisa: {str(e)}")
    
    def delete(self, survey_id: int) -> bool:
        """Deleta uma pesquisa (soft delete)"""
        try:
            survey = Survey.query.get(survey_id)
            if not survey:
                raise NotFoundError(f"Pesquisa com ID {survey_id} não encontrada")
            
            survey.is_active = False
            db.session.commit()
            return True
        except NotFoundError:
            raise
        except Exception as e:
            db.session.rollback()
            raise DatabaseError(f"Erro ao deletar pesquisa: {str(e)}")
    
    def get_expired_surveys(self) -> List[SurveyDTO]:
        """Busca pesquisas expiradas"""
        try:
            surveys = Survey.query.filter(
                Survey.expires_at < datetime.utcnow(),
                Survey.is_active == True
            ).all()
            return [self._to_dto(survey) for survey in surveys]
        except Exception as e:
            raise DatabaseError(f"Erro ao buscar pesquisas expiradas: {str(e)}")
    
    def _to_dto(self, survey: Survey) -> SurveyDTO:
        """Converte modelo para DTO"""
        if not survey:
            return None
        
        return SurveyDTO(
            id=survey.id,
            token=survey.token,
            title=survey.title,
            description=survey.description,
            admin_email=survey.admin_email,
            admin_name=survey.admin_name,
            created_at=survey.created_at,
            expires_at=survey.expires_at,
            is_expired=survey.is_expired,
            is_active=survey.is_active,
            creator_id=survey.creator_id
        ) 