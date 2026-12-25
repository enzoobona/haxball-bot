# Contrato definido en la fase 0. Implementa: Task D / cierre.
from fastapi import APIRouter, Depends

from bracket.config import config
from bracket.models.db.features import Home, TournamentOverview, TournamentResult
from bracket.models.db.user import UserPublic
from bracket.routes.auth import user_authenticated_or_public_dashboard
from bracket.routes.models import HomeResponse, TournamentOverviewResponse, TournamentResultResponse
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/home", response_model=HomeResponse)
async def get_home() -> HomeResponse:
    """Portada. Público: solo torneos con dashboard_public."""
    return HomeResponse(data=Home())


@router.get("/tournaments/{tournament_id}/overview", response_model=TournamentOverviewResponse)
async def get_overview(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> TournamentOverviewResponse:
    """Portada del torneo."""
    return TournamentOverviewResponse(data=TournamentOverview())


@router.get("/tournaments/{tournament_id}/result", response_model=TournamentResultResponse)
async def get_result(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> TournamentResultResponse:
    """Campeón, subcampeón y goleador (web, stream y bot)."""
    return TournamentResultResponse(data=TournamentResult())
