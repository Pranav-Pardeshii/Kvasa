"""Public cross-module interface for sessions and user profiles."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.schemas import UserProfileResponse


async def get_user_profile_for_owner(
    session: AsyncSession,
    owner_subject: str,
) -> UserProfileResponse:
    from app.modules.sessions.service import SessionService

    return await SessionService(session).get_user_profile(owner_subject)


__all__ = ["UserProfileResponse", "get_user_profile_for_owner"]
