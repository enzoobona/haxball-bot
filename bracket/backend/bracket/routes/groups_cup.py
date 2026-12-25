# Contrato definido en la fase 0. Implementa: Task A.
from fastapi import APIRouter, Depends

from bracket.config import config
from bracket.models.db.features import GroupsCupBody
from bracket.models.db.user import UserPublic
from bracket.routes.auth import admin_authenticated, user_authenticated_for_tournament
from bracket.routes.models import SuccessResponse
from bracket.routes.util import not_implemented
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.post("/tournaments/{tournament_id}/groups_cup", response_model=SuccessResponse)
async def create_groups_cup(
    tournament_id: TournamentId,
    body: GroupsCupBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Asistente: arma grupos y copa."""
    raise not_implemented()


@router.post("/tournaments/{tournament_id}/groups_cup/advance", response_model=SuccessResponse)
async def advance_groups_cup(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Pasa los clasificados a la copa."""
    raise not_implemented()
