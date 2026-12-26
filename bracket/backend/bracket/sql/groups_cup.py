from bracket.database import database
from bracket.schema import group_cup_settings, stage_item_inputs, tournaments
from bracket.utils.id_types import StageId, StageItemId, StageItemInputId, TeamId, TournamentId


class GroupCupSettings:
    def __init__(self, row: dict[str, int]) -> None:
        self.group_stage_id = StageId(row["group_stage_id"])
        self.cup_stage_id = StageId(row["cup_stage_id"])
        self.qualifiers_per_group = row["qualifiers_per_group"]
        self.best_thirds = row["best_thirds"]


async def sql_get_group_cup_settings(tournament_id: TournamentId) -> GroupCupSettings | None:
    row = await database.fetch_one(
        group_cup_settings.select().where(group_cup_settings.c.tournament_id == tournament_id)
    )
    return GroupCupSettings(dict(row._mapping)) if row is not None else None


async def sql_lock_tournament(tournament_id: TournamentId) -> None:
    """Evita que un doble clic arme o avance la copa dos veces. Usar dentro de transacción."""
    await database.fetch_one(
        tournaments.select().where(tournaments.c.id == tournament_id).with_for_update()
    )


async def sql_set_cup_input(
    stage_item_input_id: StageItemInputId,
    winner_from_stage_item_id: StageItemId | None,
    winner_position: int | None,
    team_id: TeamId | None,
) -> None:
    await database.execute(
        stage_item_inputs.update().where(stage_item_inputs.c.id == stage_item_input_id),
        values={
            "winner_from_stage_item_id": winner_from_stage_item_id,
            "winner_position": winner_position,
            "team_id": team_id,
        },
    )
