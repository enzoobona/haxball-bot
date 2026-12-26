"""
Equipos generales: se crean una vez y se suman a muchos torneos. Cada torneo tiene su copia
(con sus jugadores y estadísticas) enlazada por `teams.catalog_team_id`.
"""

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from heliclockter import datetime_utc

from bracket.config import config
from bracket.database import database
from bracket.logic.subscriptions import check_requirement
from bracket.logic.teams import copy_image
from bracket.logic.uploaded_files import (
    get_logo_extension,
    read_logo_content,
    remove_uploaded_file,
    save_uploaded_file,
)
from bracket.models.db.features import (
    CatalogSelectionBody,
    CatalogTeam,
    CatalogTeamBody,
)
from bracket.models.db.team import TeamInsertable, TeamStyle
from bracket.models.db.tournament import Tournament
from bracket.models.db.user import UserPublic
from bracket.routes.auth import user_authenticated, user_authenticated_for_tournament
from bracket.routes.models import CatalogTeamResponse, CatalogTeamsResponse, SuccessResponse
from bracket.routes.util import disallow_archived_tournament
from bracket.schema import teams
from bracket.sql.catalog import (
    sql_catalog_name_taken,
    sql_get_catalog_teams,
    sql_insert_catalog_team,
)
from bracket.sql.teams import get_teams_with_members
from bracket.utils.id_types import TournamentId
from bracket.utils.types import assert_some

router = APIRouter(prefix=config.api_prefix)


async def global_admin_authenticated(
    user: UserPublic = Depends(user_authenticated),
) -> UserPublic:
    if not user.is_global_admin:
        raise HTTPException(403, "Solo el administrador general puede gestionar los equipos")
    return user


async def _get_or_404(catalog_team_id: int) -> CatalogTeam:
    found = await sql_get_catalog_teams(ids=[catalog_team_id])
    if not found:
        raise HTTPException(404, "No se encontró el equipo")
    return found[0]


async def _admin_club_id(user: UserPublic) -> int:
    club_id = await database.fetch_val(
        "SELECT min(club_id) FROM users_x_clubs WHERE user_id = :user_id",
        values={"user_id": user.id},
    ) or await database.fetch_val("SELECT min(id) FROM clubs")
    if club_id is None:
        raise HTTPException(400, "Primero creá un club")
    return int(club_id)


async def _sync_tournament_copies(team: CatalogTeam) -> None:
    """Los cambios del equipo general llegan a los torneos que no están archivados."""
    copies = await database.fetch_all(
        """
        SELECT t.id, t.logo_path FROM teams t
        JOIN tournaments tn ON tn.id = t.tournament_id
        WHERE t.catalog_team_id = :id AND tn.status != 'ARCHIVED'
        """,
        values={"id": team.id},
    )
    for copy in copies:
        logo_path = copy["logo_path"]
        new_logo = await copy_image(team.image_path, "catalog-images", "team-logos")
        await database.execute(
            teams.update().where(teams.c.id == copy["id"]),
            values={"name": team.name, "emoji": team.emoji, "logo_path": new_logo or logo_path},
        )
        if new_logo is not None and logo_path is not None:
            await remove_uploaded_file(f"static/team-logos/{logo_path}")


@router.get("/catalog_teams", response_model=CatalogTeamsResponse)
async def get_catalog_teams(
    _: UserPublic = Depends(global_admin_authenticated),
) -> CatalogTeamsResponse:
    return CatalogTeamsResponse(data=await sql_get_catalog_teams())


@router.post("/catalog_teams", response_model=CatalogTeamResponse)
async def create_catalog_team(
    body: CatalogTeamBody, user: UserPublic = Depends(global_admin_authenticated)
) -> CatalogTeamResponse:
    if await sql_catalog_name_taken(body.name):
        raise HTTPException(400, "Ya existe un equipo con ese nombre")
    created = await sql_insert_catalog_team(await _admin_club_id(user), body)
    return CatalogTeamResponse(data=await _get_or_404(created))


@router.put("/catalog_teams/{catalog_team_id}", response_model=CatalogTeamResponse)
async def update_catalog_team(
    catalog_team_id: int,
    body: CatalogTeamBody,
    _: UserPublic = Depends(global_admin_authenticated),
) -> CatalogTeamResponse:
    await _get_or_404(catalog_team_id)
    if await sql_catalog_name_taken(body.name, except_id=catalog_team_id):
        raise HTTPException(400, "Ya existe un equipo con ese nombre")

    async with database.transaction():
        await database.execute(
            "UPDATE catalog_teams SET name = :name, kind = :kind, emoji = :emoji WHERE id = :id",
            values={
                "id": catalog_team_id,
                "name": body.name,
                "kind": body.kind,
                "emoji": body.emoji,
            },
        )
        team = await _get_or_404(catalog_team_id)
        await _sync_tournament_copies(team.model_copy(update={"image_path": None}))
    return CatalogTeamResponse(data=team)


@router.delete("/catalog_teams/{catalog_team_id}", response_model=SuccessResponse)
async def delete_catalog_team(
    catalog_team_id: int, _: UserPublic = Depends(global_admin_authenticated)
) -> SuccessResponse:
    """Los torneos que ya lo usan conservan su copia."""
    team = await _get_or_404(catalog_team_id)
    await database.execute(
        "DELETE FROM catalog_teams WHERE id = :id", values={"id": catalog_team_id}
    )
    if team.image_path is not None:
        await remove_uploaded_file(f"static/catalog-images/{team.image_path}")
    return SuccessResponse()


@router.post("/catalog_teams/{catalog_team_id}/image", response_model=CatalogTeamResponse)
async def upload_catalog_team_image(
    catalog_team_id: int,
    file: UploadFile,
    _: UserPublic = Depends(global_admin_authenticated),
) -> CatalogTeamResponse:
    old = await _get_or_404(catalog_team_id)
    filename = f"{uuid4()}{get_logo_extension(file)}"
    await save_uploaded_file(f"static/catalog-images/{filename}", await read_logo_content(file))
    await database.execute(
        "UPDATE catalog_teams SET image_path = :path WHERE id = :id",
        values={"path": filename, "id": catalog_team_id},
    )
    if old.image_path is not None:
        await remove_uploaded_file(f"static/catalog-images/{old.image_path}")

    team = await _get_or_404(catalog_team_id)
    await _sync_tournament_copies(team)
    return CatalogTeamResponse(data=team)


@router.post("/import_tournament_teams", response_model=SuccessResponse)
async def import_tournament_teams(
    _: UserPublic = Depends(global_admin_authenticated),
) -> SuccessResponse:
    """Pasa a generales los equipos que ya existían dentro de torneos (uno por nombre)."""
    rows = await database.fetch_all(
        """
        SELECT t.id, t.name, t.emoji, t.logo_path, tn.club_id
        FROM teams t JOIN tournaments tn ON tn.id = t.tournament_id
        WHERE t.catalog_team_id IS NULL
        ORDER BY (t.logo_path IS NULL), t.created DESC
        """
    )
    by_name = {team.name.lower(): team.id for team in await sql_get_catalog_teams()}

    async with database.transaction():
        for row in rows:
            key = row["name"].lower()
            if key not in by_name:
                body = CatalogTeamBody(name=row["name"][:60], kind="CLUB", emoji=row["emoji"])
                by_name[key] = await sql_insert_catalog_team(row["club_id"], body)
                image = await copy_image(row["logo_path"], "team-logos", "catalog-images")
                await database.execute(
                    "UPDATE catalog_teams SET image_path = :path WHERE id = :id",
                    values={"path": image, "id": by_name[key]},
                )
            await database.execute(
                teams.update().where(teams.c.id == row["id"]),
                values={"catalog_team_id": by_name[key]},
            )
    return SuccessResponse()


@router.get("/tournaments/{tournament_id}/catalog_teams", response_model=CatalogTeamsResponse)
async def get_available_catalog_teams(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
) -> CatalogTeamsResponse:
    return CatalogTeamsResponse(data=await sql_get_catalog_teams(missing_in=tournament_id))


@router.post("/tournaments/{tournament_id}/catalog_teams", response_model=SuccessResponse)
async def add_catalog_teams_to_tournament(
    tournament_id: TournamentId,
    body: CatalogSelectionBody,
    user: UserPublic = Depends(user_authenticated_for_tournament),
    _: Tournament = Depends(disallow_archived_tournament),
) -> SuccessResponse:
    selected = await sql_get_catalog_teams(ids=body.catalog_team_ids, missing_in=tournament_id)
    check_requirement(
        await get_teams_with_members(tournament_id), user, "max_teams", additions=len(selected)
    )

    async with database.transaction():
        for team in selected:
            # La camiseta se toma de la última vez que este equipo jugó.
            previous = await database.fetch_one(
                teams.select()
                .where(teams.c.catalog_team_id == team.id)
                .order_by(teams.c.created.desc())
                .limit(1)
            )
            style = (
                TeamStyle()
                if previous is None
                else TeamStyle.model_validate(dict(assert_some(previous)._mapping))
            )
            values = TeamInsertable(
                **style.model_dump(exclude={"emoji"}),
                emoji=team.emoji,
                name=team.name,
                active=True,
                created=datetime_utc.now(),
                tournament_id=tournament_id,
                logo_path=await copy_image(team.image_path, "catalog-images", "team-logos"),
            ).model_dump()
            await database.execute(teams.insert(), values={**values, "catalog_team_id": team.id})

    return SuccessResponse()
