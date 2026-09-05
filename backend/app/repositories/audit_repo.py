import uuid
from typing import Optional, Sequence, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AuditLog, session)

    async def list_for_entity(
        self,
        entity_type: str,
        entity_id: str,
    ) -> Sequence[AuditLog]:
        stmt = (
            select(AuditLog)
            .where(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(AuditLog.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_filtered(
        self,
        merchant_id: Optional[uuid.UUID] = None,
        actor_type: Optional[str] = None,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[AuditLog], int]:
        stmt = select(AuditLog)
        count_stmt = select(func.count()).select_from(AuditLog)

        if merchant_id:
            stmt = stmt.where(AuditLog.merchant_id == merchant_id)
            count_stmt = count_stmt.where(AuditLog.merchant_id == merchant_id)

        if actor_type:
            stmt = stmt.where(AuditLog.actor_type == actor_type)
            count_stmt = count_stmt.where(AuditLog.actor_type == actor_type)

        if action:
            stmt = stmt.where(AuditLog.action == action)
            count_stmt = count_stmt.where(AuditLog.action == action)

        if entity_type:
            stmt = stmt.where(AuditLog.entity_type == entity_type)
            count_stmt = count_stmt.where(AuditLog.entity_type == entity_type)

        stmt = stmt.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)

        total_count = (await self.session.execute(count_stmt)).scalar_one()
        items = (await self.session.execute(stmt)).scalars().all()

        return items, total_count
