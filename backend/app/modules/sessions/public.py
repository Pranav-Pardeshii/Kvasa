"""Public cross-module interface for sessions and vault telemetry."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sessions.schemas import VaultTelemetryResponse


async def get_vault_telemetry_for_owner(
    session: AsyncSession,
    owner_subject: str,
) -> VaultTelemetryResponse:
    from app.modules.sessions.service import SessionService

    return await SessionService(session).get_vault_telemetry(owner_subject)


__all__ = ["VaultTelemetryResponse", "get_vault_telemetry_for_owner"]
