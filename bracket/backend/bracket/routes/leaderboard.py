# Contrato definido en la fase 0. Implementa: Task C.
from fastapi import APIRouter

from bracket.config import config
from bracket.routes.models import LeaderboardResponse
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(tournament_id: TournamentId | None = None) -> LeaderboardResponse:
    """Ranking de jugadores con cuenta. Público."""
    return LeaderboardResponse(data=[])
