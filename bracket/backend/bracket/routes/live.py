"""Partido en juego: lo informa el bot y lo lee la portada."""

from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from bracket.config import config
from bracket.models.db.features import LiveStateBody
from bracket.models.db.user import UserPublic
from bracket.routes.auth import admin_authenticated, user_authenticated_for_tournament
from bracket.routes.models import LiveResponse, SuccessResponse
from bracket.sql.live import (
    sql_delete_live_state,
    sql_get_live_matches,
    sql_match_is_playable,
    sql_save_live_state,
)
from bracket.utils.id_types import MatchId, TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/live", response_model=LiveResponse)
async def get_live_matches() -> LiveResponse:
    """Público: solo torneos con dashboard_public."""
    return LiveResponse(data=await sql_get_live_matches())


@router.put("/tournaments/{tournament_id}/matches/{match_id}/live", response_model=SuccessResponse)
async def update_live_state(
    tournament_id: TournamentId,
    match_id: MatchId,
    body: LiveStateBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    if not await sql_match_is_playable(tournament_id, match_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No hay un partido pendiente con ese id")
    await sql_save_live_state(match_id, body)
    return SuccessResponse()


@router.delete(
    "/tournaments/{tournament_id}/matches/{match_id}/live", response_model=SuccessResponse
)
async def delete_live_state(
    tournament_id: TournamentId,
    match_id: MatchId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """El partido se canceló."""
    await sql_delete_live_state(tournament_id, match_id)
    return SuccessResponse()
