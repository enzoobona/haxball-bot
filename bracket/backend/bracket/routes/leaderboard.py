from fastapi import APIRouter

from bracket.config import config
from bracket.routes.models import LeaderboardResponse, LeaderboardTournamentsResponse
from bracket.sql.profiles import sql_get_leaderboard, sql_get_leaderboard_tournaments
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(tournament_id: TournamentId | None = None) -> LeaderboardResponse:
    """Ranking de jugadores con cuenta. Público."""
    return LeaderboardResponse(data=await sql_get_leaderboard(tournament_id))


@router.get("/leaderboard/tournaments", response_model=LeaderboardTournamentsResponse)
async def get_leaderboard_tournaments() -> LeaderboardTournamentsResponse:
    """Torneos del filtro del leaderboard. Público."""
    return LeaderboardTournamentsResponse(data=await sql_get_leaderboard_tournaments())
