from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import User, Soul, UserSoulRelation
from typing import Optional


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def is_subscribed(self, user_id: int) -> bool:
        user = await self.get_user_by_id(user_id)
        return user.is_subscribed if user else False


class SoulService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_soul_by_id(self, soul_id: int) -> Optional[Soul]:
        result = await self.session.execute(select(Soul).where(Soul.id == soul_id))
        return result.scalar_one_or_none()


class UserSoulRelationService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_relation(
        self, user_id: int, soul_id: int
    ) -> Optional[UserSoulRelation]:
        result = await self.session.execute(
            select(UserSoulRelation).where(
                UserSoulRelation.user_id == user_id, UserSoulRelation.soul_id == soul_id
            )
        )
        return result.scalar_one_or_none()

    async def can_chat(
        self, user_id: int, soul_id: int
    ) -> tuple[bool, Optional[UserSoulRelation]]:
        """Check if user can chat with soul based on subscription and trial count"""
        # Get user subscription status
        user_service = UserService(self.session)
        is_subscribed = await user_service.is_subscribed(user_id)

        # Get relation
        relation = await self.get_relation(user_id, soul_id)

        # If no relation exists, create one
        if not relation:
            relation = UserSoulRelation(
                user_id=user_id,
                soul_id=soul_id,
                intimacy=0,
                possession=0.0,
                trial_count=0,
            )
            self.session.add(relation)
            await self.session.commit()
            await self.session.refresh(relation)
            return True, relation

        # Check subscription and trial count
        if not is_subscribed and relation.trial_count >= 2:
            return False, relation

        return True, relation

    async def update_after_chat(self, user_id: int, soul_id: int) -> UserSoulRelation:
        """Update intimacy and trial count after successful chat"""
        relation = await self.get_relation(user_id, soul_id)
        if relation:
            relation.intimacy += 1
            relation.trial_count += 1
            # Update possession based on intimacy (simple formula)
            relation.possession = min(1.0, relation.intimacy / 100.0)
            await self.session.commit()
            await self.session.refresh(relation)
        return relation
