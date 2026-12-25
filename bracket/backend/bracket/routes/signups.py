# Contrato definido en la fase 0. Implementa: Task B.
from fastapi import APIRouter, Depends

from bracket.config import config
from bracket.models.db.features import SignupSettingsBody, SignupStatusBody
from bracket.models.db.user import UserPublic
from bracket.routes.auth import (
    admin_authenticated,
    user_authenticated,
    user_authenticated_for_tournament,
)
from bracket.routes.models import (
    PremieresResponse,
    SignupResponse,
    SignupsResponse,
    SuccessResponse,
)
from bracket.routes.util import not_implemented
from bracket.utils.id_types import TournamentId

router = APIRouter(prefix=config.api_prefix)


@router.get("/premieres", response_model=PremieresResponse)
async def get_premieres() -> PremieresResponse:
    """Próximos estrenos. Público: solo torneos con dashboard_public."""
    return PremieresResponse(data=[])


@router.put("/tournaments/{tournament_id}/signup_settings", response_model=SuccessResponse)
async def update_signup_settings(
    tournament_id: TournamentId,
    body: SignupSettingsBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Cupo, cierre y anuncio."""
    raise not_implemented()


@router.get("/tournaments/{tournament_id}/signups", response_model=SignupsResponse)
async def get_signups(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SignupsResponse:
    """Lista completa para el admin."""
    return SignupsResponse(data=[])


@router.post("/tournaments/{tournament_id}/signups", response_model=SignupResponse)
async def create_signup(
    tournament_id: TournamentId, user: UserPublic = Depends(user_authenticated)
) -> SignupResponse:
    """Anotarse con la cuenta propia."""
    raise not_implemented()


@router.delete("/tournaments/{tournament_id}/signups/me", response_model=SuccessResponse)
async def delete_own_signup(
    tournament_id: TournamentId, user: UserPublic = Depends(user_authenticated)
) -> SuccessResponse:
    """Darse de baja."""
    raise not_implemented()


@router.put("/tournaments/{tournament_id}/signups/{signup_id}", response_model=SignupResponse)
async def update_signup(
    tournament_id: TournamentId,
    signup_id: int,
    body: SignupStatusBody,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
) -> SignupResponse:
    """El admin confirma o rechaza."""
    raise not_implemented()
