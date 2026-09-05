import uuid
from typing import Any, Dict, Optional, Sequence, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.repositories.audit_repo import AuditLogRepository
from app.schemas.audit_log import AuditLogCreate
from app.services.base import BaseService


class AuditService(BaseService):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.repo = AuditLogRepository(session)

    async def log_action(
        self,
        action: str,
        actor_type: str,
        entity_type: str,
        merchant_id: Optional[uuid.UUID] = None,
        actor_id: Optional[str] = None,
        entity_id: Optional[str] = None,
        model_version: Optional[str] = None,
        decision_metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """
        Appends an immutable audit log entry.
        Never logs sensitive credentials, tokens, or unnecessary personal data.
        """
        entry = AuditLog(
            merchant_id=merchant_id,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            model_version=model_version,
            decision_metadata=decision_metadata or {},
        )
        return await self.repo.create(entry)

    async def list_audit_logs(
        self,
        merchant_id: Optional[uuid.UUID] = None,
        actor_type: Optional[str] = None,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[AuditLog], int]:
        return await self.repo.list_filtered(
            merchant_id=merchant_id,
            actor_type=actor_type,
            action=action,
            entity_type=entity_type,
            skip=skip,
            limit=limit,
        )
