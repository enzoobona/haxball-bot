# Contrato definido en la fase 0. Implementa: Task B.
from fastapi import APIRouter, Depends, UploadFile

from bracket.config import config
from bracket.models.db.features import CatalogTeamBody
from bracket.models.db.user import UserPublic
from bracket.routes.auth import admin_authenticated, user_authenticated_for_club
from bracket.routes.models import CatalogTeamResponse, CatalogTeamsResponse, SuccessResponse
from bracket.routes.util import not_implemented
from bracket.utils.id_types import ClubId

router = APIRouter(prefix=config.api_prefix)


@router.get("/clubs/{club_id}/catalog_teams", response_model=CatalogTeamsResponse)
async def get_catalog_teams(
    club_id: ClubId, _: UserPublic = Depends(user_authenticated_for_club)
) -> CatalogTeamsResponse:
    """Catálogo de la organización."""
    return CatalogTeamsResponse(data=[])


@router.post("/clubs/{club_id}/catalog_teams", response_model=CatalogTeamResponse)
async def create_catalog_team(
    club_id: ClubId,
    body: CatalogTeamBody,
    _: UserPublic = Depends(user_authenticated_for_club),
    __: UserPublic = Depends(admin_authenticated),
) -> CatalogTeamResponse:
    """Alta."""
    raise not_implemented()


@router.put("/clubs/{club_id}/catalog_teams/{catalog_team_id}", response_model=CatalogTeamResponse)
async def update_catalog_team(
    club_id: ClubId,
    catalog_team_id: int,
    body: CatalogTeamBody,
    _: UserPublic = Depends(user_authenticated_for_club),
    __: UserPublic = Depends(admin_authenticated),
) -> CatalogTeamResponse:
    """Edición."""
    raise not_implemented()


@router.delete("/clubs/{club_id}/catalog_teams/{catalog_team_id}", response_model=SuccessResponse)
async def delete_catalog_team(
    club_id: ClubId,
    catalog_team_id: int,
    _: UserPublic = Depends(user_authenticated_for_club),
    __: UserPublic = Depends(admin_authenticated),
) -> SuccessResponse:
    """Baja."""
    raise not_implemented()


@router.post(
    "/clubs/{club_id}/catalog_teams/{catalog_team_id}/image", response_model=CatalogTeamResponse
)
async def upload_catalog_team_image(
    club_id: ClubId,
    catalog_team_id: int,
    file: UploadFile,
    _: UserPublic = Depends(user_authenticated_for_club),
    __: UserPublic = Depends(admin_authenticated),
) -> CatalogTeamResponse:
    """Imagen para la web."""
    raise not_implemented()
