"""Lo que hacen los viewers con cada partido: prode y figura del partido."""

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette import status

from bracket.config import config
from bracket.models.db.features import BotMvpVoteBody, MvpVoteBody, PredictionBody, Prode
from bracket.models.db.user import UserPublic
from bracket.routes.auth import (
    admin_authenticated,
    check_jwt_and_get_user,
    oauth2_scheme,
    user_authenticated,
    user_authenticated_for_tournament,
    user_authenticated_or_public_dashboard,
)
from bracket.routes.models import MvpResponse, ProdeResponse, SuccessResponse
from bracket.sql.fan import (
    sql_close_predictions,
    sql_get_mvp_matches,
    sql_get_prode_matches,
    sql_get_prode_ranking,
    sql_is_prediction_open,
    sql_save_mvp_vote,
    sql_save_prediction,
    user_voter_key,
    voter_key_of_auth,
)
from bracket.utils.id_types import MatchId, TournamentId

router = APIRouter(prefix=config.api_prefix)


async def optional_user(request: Request) -> UserPublic | None:
    try:
        token = await oauth2_scheme(request)
        user = None if token is None else await check_jwt_and_get_user(token)
    except HTTPException:
        return None
    return None if user is None else UserPublic.model_validate(user.model_dump())


@router.get("/tournaments/{tournament_id}/prode", response_model=ProdeResponse)
async def get_prode(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
    user: UserPublic | None = Depends(optional_user),
) -> ProdeResponse:
    """Partidos para pronosticar (con lo que puso quien consulta) y la tabla."""
    user_id = None if user is None else user.id
    return ProdeResponse(
        data=Prode(
            matches=await sql_get_prode_matches(tournament_id, user_id),
            ranking=await sql_get_prode_ranking(tournament_id, user_id),
        )
    )


@router.put(
    "/tournaments/{tournament_id}/matches/{match_id}/prediction", response_model=SuccessResponse
)
async def save_prediction(
    tournament_id: TournamentId,
    match_id: MatchId,
    body: PredictionBody,
    user: UserPublic = Depends(user_authenticated),
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> SuccessResponse:
    is_open = await sql_is_prediction_open(tournament_id, match_id)
    if is_open is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Partido no encontrado")
    if not is_open:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El prode de este partido ya cerró")
    await sql_save_prediction(match_id, user.id, body.score1, body.score2)
    return SuccessResponse()


@router.post(
    "/tournaments/{tournament_id}/matches/{match_id}/prode/close", response_model=SuccessResponse
)
async def close_predictions(
    tournament_id: TournamentId,
    match_id: MatchId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Lo llama el bot cuando arranca el partido."""
    if await sql_is_prediction_open(tournament_id, match_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Partido no encontrado")
    await sql_close_predictions(match_id)
    return SuccessResponse()


@router.get("/tournaments/{tournament_id}/mvp", response_model=MvpResponse)
async def get_mvp(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
    user: UserPublic | None = Depends(optional_user),
) -> MvpResponse:
    voter = None if user is None else user_voter_key(user.id)
    return MvpResponse(data=await sql_get_mvp_matches(tournament_id, voter))


async def _vote(
    tournament_id: TournamentId, match_id: MatchId, player_id: int, voter_key: str
) -> None:
    matches = await sql_get_mvp_matches(tournament_id, None)
    match = next((m for m in matches if m.match_id == match_id), None)
    if match is None or not match.open:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "La votación de este partido está cerrada")
    if all(candidate.player_id != player_id for candidate in match.candidates):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ese jugador no jugó el partido")
    await sql_save_mvp_vote(match_id, player_id, voter_key)


@router.put(
    "/tournaments/{tournament_id}/matches/{match_id}/mvp_vote", response_model=SuccessResponse
)
async def vote_mvp(
    tournament_id: TournamentId,
    match_id: MatchId,
    body: MvpVoteBody,
    user: UserPublic = Depends(user_authenticated),
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> SuccessResponse:
    await _vote(tournament_id, match_id, body.player_id, user_voter_key(user.id))
    return SuccessResponse()


@router.post(
    "/tournaments/{tournament_id}/matches/{match_id}/mvp_vote/bot", response_model=SuccessResponse
)
async def vote_mvp_from_room(
    tournament_id: TournamentId,
    match_id: MatchId,
    body: BotMvpVoteBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Voto escrito en el chat de la sala. Lo manda el bot con el `auth` de quien votó."""
    await _vote(tournament_id, match_id, body.player_id, await voter_key_of_auth(body.auth))
    return SuccessResponse()
