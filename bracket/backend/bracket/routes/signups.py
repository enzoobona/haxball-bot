"""Inscripción de viewers con cuenta y anuncio de próximos torneos."""

from fastapi import APIRouter, Depends, HTTPException
from heliclockter import datetime_utc
from starlette import status

from bracket.config import config
from bracket.logic.subscriptions import check_requirement
from bracket.logic.tournament_profiles import plan_profiles_for_tournament
from bracket.models.db.features import SignupSettingsBody, SignupStatusBody
from bracket.models.db.profile import PlayerProfile
from bracket.models.db.tournament import Tournament, TournamentStatus
from bracket.models.db.user import UserPublic
from bracket.routes.auth import (
    admin_authenticated,
    user_authenticated,
    user_authenticated_for_tournament,
)
from bracket.routes.models import (
    MySignupResponse,
    PremieresResponse,
    SignupResponse,
    SignupSettingsResponse,
    SignupsResponse,
    SuccessResponse,
)
from bracket.routes.util import disallow_archived_tournament
from bracket.sql.overview import sql_get_premieres
from bracket.sql.players import get_all_players_in_tournament, sql_add_profiles_to_tournament
from bracket.sql.profiles import sql_get_profile_by_id, sql_get_profile_by_user
from bracket.sql.signups import (
    sql_count_confirmed_signups,
    sql_create_signup,
    sql_delete_signup,
    sql_get_signup,
    sql_get_signup_settings,
    sql_get_signups,
    sql_set_signup_status,
    sql_update_signup_settings,
)
from bracket.sql.tournaments import sql_get_tournament
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


def _bad_request(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_400_BAD_REQUEST, detail)


async def _own_profile(user: UserPublic) -> PlayerProfile:
    profile = await sql_get_profile_by_user(user.id)
    if profile is None:
        raise _bad_request("Primero creá tu jugador en Mi jugador")
    return profile


async def _open_public_tournament(tournament_id: TournamentId) -> Tournament:
    tournament = await sql_get_tournament(tournament_id)
    if not tournament.dashboard_public or tournament.status != TournamentStatus.OPEN:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El torneo no está disponible")
    return tournament


@router.get("/premieres", response_model=PremieresResponse)
async def get_premieres() -> PremieresResponse:
    """Próximos estrenos. Público: solo torneos con dashboard_public."""
    return PremieresResponse(data=await sql_get_premieres())


@router.get("/tournaments/{tournament_id}/signup_settings", response_model=SignupSettingsResponse)
async def get_signup_settings(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SignupSettingsResponse:
    return SignupSettingsResponse(data=await sql_get_signup_settings(tournament_id))


@router.put("/tournaments/{tournament_id}/signup_settings", response_model=SuccessResponse)
async def update_signup_settings(
    tournament_id: TournamentId,
    body: SignupSettingsBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
    ___: Tournament = Depends(disallow_archived_tournament),
) -> SuccessResponse:
    """Cupo, cierre y anuncio."""
    await sql_update_signup_settings(tournament_id, body)
    return SuccessResponse()


@router.get("/tournaments/{tournament_id}/signups", response_model=SignupsResponse)
async def get_signups(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SignupsResponse:
    """Lista completa para el admin."""
    return SignupsResponse(data=await sql_get_signups(tournament_id))


@router.get("/tournaments/{tournament_id}/signups/me", response_model=MySignupResponse)
async def get_own_signup(
    tournament_id: TournamentId, user: UserPublic = Depends(user_authenticated)
) -> MySignupResponse:
    profile = await sql_get_profile_by_user(user.id)
    if profile is None:
        return MySignupResponse(data=None)
    return MySignupResponse(data=await sql_get_signup(tournament_id, profile_id=profile.id))


@router.post("/tournaments/{tournament_id}/signups", response_model=SignupResponse)
async def create_signup(
    tournament_id: TournamentId, user: UserPublic = Depends(user_authenticated)
) -> SignupResponse:
    """Anotarse con la cuenta propia. Con el cupo lleno se entra en lista de espera."""
    tournament = await _open_public_tournament(tournament_id)
    settings = await sql_get_signup_settings(tournament_id)
    now = datetime_utc.now()
    if (
        not settings.signup_enabled
        or tournament.start_time <= now
        or (settings.signup_closes_at is not None and settings.signup_closes_at <= now)
    ):
        raise _bad_request("La inscripción está cerrada")

    profile = await _own_profile(user)
    full = (
        settings.signup_capacity is not None
        and await sql_count_confirmed_signups(tournament_id) >= settings.signup_capacity
    )
    await sql_create_signup(tournament_id, profile.id, "WAITLIST" if full else "PENDING")
    signup = await sql_get_signup(tournament_id, profile_id=profile.id)
    assert signup is not None
    return SignupResponse(data=signup)


@router.delete("/tournaments/{tournament_id}/signups/me", response_model=SuccessResponse)
async def delete_own_signup(
    tournament_id: TournamentId, user: UserPublic = Depends(user_authenticated)
) -> SuccessResponse:
    """Darse de baja."""
    tournament = await _open_public_tournament(tournament_id)
    if tournament.start_time <= datetime_utc.now():
        raise _bad_request("El torneo ya empezó: hablá con el organizador para bajarte")
    profile = await _own_profile(user)
    signup = await sql_get_signup(tournament_id, profile_id=profile.id)
    # Un rechazo no se borra: si no, bastaría con darse de baja para volver a anotarse.
    if signup is not None and signup.status != "REJECTED":
        await sql_delete_signup(tournament_id, profile.id)
    return SuccessResponse()


@router.put("/tournaments/{tournament_id}/signups/{signup_id}", response_model=SignupResponse)
async def update_signup(
    tournament_id: TournamentId,
    signup_id: int,
    body: SignupStatusBody,
    user: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
    ___: Tournament = Depends(disallow_archived_tournament),
) -> SignupResponse:
    """El admin confirma, rechaza o pasa a espera. Confirmar suma al jugador al torneo."""
    signup = await sql_get_signup(tournament_id, signup_id=signup_id)
    if signup is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inscripción no encontrada")

    if body.status == "CONFIRMED" and signup.status != "CONFIRMED":
        settings = await sql_get_signup_settings(tournament_id)
        if (
            settings.signup_capacity is not None
            and await sql_count_confirmed_signups(tournament_id) >= settings.signup_capacity
        ):
            raise _bad_request("El cupo está completo")

        profile = await sql_get_profile_by_id(signup.profile_id)
        assert profile is not None
        existing = await get_all_players_in_tournament(tournament_id)
        plan = plan_profiles_for_tournament(existing, [profile])
        check_requirement(existing, user, "max_players", additions=len(plan.to_insert))
        await sql_add_profiles_to_tournament(tournament_id, plan)

    await sql_set_signup_status(signup_id, body.status)
    updated = await sql_get_signup(tournament_id, signup_id=signup_id)
    assert updated is not None
    return SignupResponse(data=updated)
