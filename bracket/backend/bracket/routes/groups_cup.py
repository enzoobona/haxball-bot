from random import SystemRandom
from string import ascii_uppercase

from fastapi import APIRouter, Depends, HTTPException
from heliclockter import datetime_utc
from starlette import status

from bracket.config import config
from bracket.database import database
from bracket.logic.scheduling.builder import build_matches_for_stage_item
from bracket.logic.scheduling.groups_cup import cup_slots, draw_groups, validate_setup
from bracket.logic.scheduling.handle_stage_activation import (
    count_pending_matches,
    get_group_and_cup_items,
    update_matches_in_activated_stage,
)
from bracket.logic.subscriptions import check_requirement
from bracket.models.db.features import GroupsCupBody, GroupsCupStatus
from bracket.models.db.stage_item import StageItemWithInputsCreate, StageType
from bracket.models.db.stage_item_inputs import (
    StageItemInputCreateBodyEmpty,
    StageItemInputCreateBodyFinal,
    StageItemInputCreateBodyTentative,
)
from bracket.models.db.tournament import Tournament
from bracket.models.db.user import UserPublic
from bracket.routes.auth import (
    admin_authenticated,
    user_authenticated_for_tournament,
    user_authenticated_or_public_dashboard,
)
from bracket.routes.models import GroupsCupStatusResponse, SuccessResponse
from bracket.routes.util import disallow_archived_tournament
from bracket.schema import group_cup_settings, stages
from bracket.sql.groups_cup import sql_get_group_cup_settings, sql_lock_tournament
from bracket.sql.stage_items import sql_create_stage_item_with_inputs
from bracket.sql.stages import (
    get_full_tournament_details,
    sql_activate_next_stage,
    sql_create_stage,
)
from bracket.sql.teams import get_teams_with_members
from bracket.utils.id_types import StageId, TeamId, TournamentId

router = APIRouter(prefix=config.api_prefix)


def bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


async def create_named_stage(tournament_id: TournamentId, name: str) -> StageId:
    stage = await sql_create_stage(tournament_id)
    await database.execute(stages.update().where(stages.c.id == stage.id), values={"name": name})
    return stage.id


@router.get("/tournaments/{tournament_id}/groups_cup", response_model=GroupsCupStatusResponse)
async def get_groups_cup(
    tournament_id: TournamentId,
    _: UserPublic | None = Depends(user_authenticated_or_public_dashboard),
) -> GroupsCupStatusResponse:
    """Estado del asistente. `data` es null si el torneo no es de grupos + copa."""
    settings = await sql_get_group_cup_settings(tournament_id)
    if settings is None:
        return GroupsCupStatusResponse(data=None)

    all_stages = await get_full_tournament_details(tournament_id)
    by_id = {stage.id: stage for stage in all_stages}
    return GroupsCupStatusResponse(
        data=GroupsCupStatus(
            group_stage_id=settings.group_stage_id,
            cup_stage_id=settings.cup_stage_id,
            qualifiers_per_group=settings.qualifiers_per_group,
            best_thirds=settings.best_thirds,
            advanced=by_id[settings.cup_stage_id].is_active,
            pending_matches=count_pending_matches(by_id[settings.group_stage_id].stage_items),
        )
    )


@router.post("/tournaments/{tournament_id}/groups_cup", response_model=SuccessResponse)
async def create_groups_cup(
    tournament_id: TournamentId,
    body: GroupsCupBody,
    user: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
    ___: Tournament = Depends(disallow_archived_tournament),
) -> SuccessResponse:
    """Asistente: arma grupos y copa."""
    team_ids = body.team_ids
    if len(team_ids) != len(set(team_ids)):
        raise bad_request("Hay equipos repetidos")

    teams = {team.id for team in await get_teams_with_members(tournament_id)}
    if not set(team_ids) <= teams:
        raise bad_request("Algún equipo no pertenece a este torneo")

    error = validate_setup(
        len(team_ids), body.group_count, body.qualifiers_per_group, body.best_thirds
    )
    if error is not None:
        raise bad_request(error)

    async with database.transaction():
        await sql_lock_tournament(tournament_id)
        if await get_full_tournament_details(tournament_id):
            raise bad_request("El torneo ya tiene fases; borralas antes de usar el asistente")

        check_requirement([], user, "max_stages", additions=2)
        check_requirement([], user, "max_stage_items", additions=body.group_count + 1)

        group_stage_id = await create_named_stage(tournament_id, "Fase de grupos")
        cup_stage_id = await create_named_stage(tournament_id, "Copa")

        group_ids = []
        for index, group in enumerate(
            draw_groups([TeamId(i) for i in team_ids], body.group_count, SystemRandom())
        ):
            item = await sql_create_stage_item_with_inputs(
                tournament_id,
                StageItemWithInputsCreate(
                    stage_id=group_stage_id,
                    name=f"Grupo {ascii_uppercase[index]}",
                    type=StageType.ROUND_ROBIN,
                    team_count=len(group),
                    inputs=[
                        StageItemInputCreateBodyFinal(slot=slot, team_id=team_id)
                        for slot, team_id in enumerate(group, start=1)
                    ],
                ),
            )
            group_ids.append(item.id)
            await build_matches_for_stage_item(item, tournament_id)

        slots = cup_slots(body.group_count, body.qualifiers_per_group, body.best_thirds)
        cup = await sql_create_stage_item_with_inputs(
            tournament_id,
            StageItemWithInputsCreate(
                stage_id=cup_stage_id,
                name="Copa",
                type=StageType.SINGLE_ELIMINATION,
                team_count=len(slots),
                inputs=[
                    StageItemInputCreateBodyEmpty(slot=number)
                    if slot.group is None
                    else StageItemInputCreateBodyTentative(
                        slot=number,
                        winner_from_stage_item_id=group_ids[slot.group],
                        winner_position=slot.position,
                    )
                    for number, slot in enumerate(slots, start=1)
                ],
            ),
        )
        await build_matches_for_stage_item(cup, tournament_id)
        await sql_activate_next_stage(group_stage_id, tournament_id)
        await database.execute(
            group_cup_settings.insert(),
            values={
                "tournament_id": tournament_id,
                "group_stage_id": group_stage_id,
                "cup_stage_id": cup_stage_id,
                "qualifiers_per_group": body.qualifiers_per_group,
                "best_thirds": body.best_thirds,
            },
        )

    return SuccessResponse()


@router.post("/tournaments/{tournament_id}/groups_cup/advance", response_model=SuccessResponse)
async def advance_groups_cup(
    tournament_id: TournamentId,
    _: UserPublic = Depends(user_authenticated_for_tournament),
    __: UserPublic = Depends(admin_authenticated),
    ___: Tournament = Depends(disallow_archived_tournament),
) -> SuccessResponse:
    """Pasa los clasificados a la copa."""
    async with database.transaction():
        await sql_lock_tournament(tournament_id)
        settings = await sql_get_group_cup_settings(tournament_id)
        if settings is None:
            raise bad_request("Este torneo no se armó con grupos + copa")

        all_stages = await get_full_tournament_details(tournament_id)
        if any(s.is_active for s in all_stages if s.id == settings.cup_stage_id):
            raise bad_request("Los clasificados ya pasaron a la copa")

        get_group_and_cup_items(all_stages, settings)
        await update_matches_in_activated_stage(tournament_id, settings.cup_stage_id)
        await sql_activate_next_stage(settings.cup_stage_id, tournament_id)
        await database.execute(
            group_cup_settings.update().where(group_cup_settings.c.tournament_id == tournament_id),
            values={"advanced_at": datetime_utc.now()},
        )

    return SuccessResponse()
