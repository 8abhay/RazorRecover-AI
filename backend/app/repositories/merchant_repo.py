from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.merchant import Merchant
from app.repositories.base import BaseRepository


class MerchantRepository(BaseRepository[Merchant]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Merchant, session)

    async def get_by_slug(self, slug: str) -> Optional[Merchant]:
        stmt = select(Merchant).where(Merchant.slug == slug)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_api_key_hash(self, api_key_hash: str) -> Optional[Merchant]:
        stmt = select(Merchant).where(
            Merchant.api_key_hash == api_key_hash,
            Merchant.is_active == True,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
