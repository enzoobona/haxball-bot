from fastapi import APIRouter, Depends

from bracket.config import config
from bracket.models.db.features import Home, TournamentOverview
from bracket.models.db.user import UserPublic
from bracket.routes.auth import user_authenticated_or_public_dashboard
from bracket.routes.models import HomeResponse, TournamentOverviewResponse, TournamentResultResponse
from bracket.sql.overview import (
    sql_get_current_tournament,
    sql_get_latest_results,
    sql_get_next_match,
    sql_get_next_premiere,
    sql_get_top_scorers,
    sql_get_tournament_result,
)
from bracket.sql.profiles import sql_get_leaderboard
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/home", response_model=HomeResponse)
async def get_home() -> HomeResponse:
    """Portada. Público: solo torneos con dashboard_public."""
    return HomeResponse(
        data=Home(
            current_tournament=await sql_get_current_tournament(),
            next_premiere=await sql_get_next_premiere(),
            leaderboard=(await sql_get_leaderboard())[:5],
        )
    )


@router.get("/tournaments/{tournament_id}/overview", response_model=TournamentOverviewResponse)
async def get_overview(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> TournamentOverviewResponse:
    """Portada del torneo."""
    return TournamentOverviewResponse(
        data=TournamentOverview(
            next_match=await sql_get_next_match(tournament_id),
            latest_results=await sql_get_latest_results(tournament_id),
            top_scorers=await sql_get_top_scorers(tournament_id),
            result=await sql_get_tournament_result(tournament_id),
        )
    )


@router.get("/tournaments/{tournament_id}/result", response_model=TournamentResultResponse)
async def get_result(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> TournamentResultResponse:
    """Campeón, subcampeón y goleador (web, stream y bot)."""
    return TournamentResultResponse(data=await sql_get_tournament_result(tournament_id))
