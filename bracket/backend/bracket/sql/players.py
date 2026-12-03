from decimal import Decimal

from heliclockter import datetime_utc

from bracket.database import database
from bracket.logic.ranking.statistics import START_ELO
from bracket.logic.tournament_profiles import ProfilesPlan
from bracket.models.db.player import (
    Player,
    PlayerBody,
    PlayersFromProfilesResult,
    PlayerToInsert,
    PlayerWithProfile,
)
from bracket.schema import players
from bracket.sql.profiles import sql_find_profile_id_for_new_player
from bracket.utils.id_types import PlayerId, PlayerProfileId, TournamentId
from bracket.utils.pagination import PaginationPlayers
from bracket.utils.types import dict_without_none


async def get_all_players_in_tournament(
    tournament_id: TournamentId,
    *,
    not_in_team: bool = False,
    pagination: PaginationPlayers | None = None,
) -> list[PlayerWithProfile]:
    not_in_team_filter = "AND players.team_id IS NULL" if not_in_team else ""
    limit_filter = "LIMIT :limit" if pagination is not None and pagination.limit is not None else ""
    offset_filter = (
        "OFFSET :offset" if pagination is not None and pagination.offset is not None else ""
    )
    sort_by = pagination.sort_by if pagination is not None else "name"
    sort_direction = pagination.sort_direction if pagination is not None else ""
    query = f"""
        SELECT
            players.*,
            (SELECT pp.name FROM player_profiles AS pp WHERE pp.id = players.profile_id)
                AS profile_name
        FROM players
        WHERE players.tournament_id = :tournament_id
        {not_in_team_filter}
        ORDER BY {sort_by} {sort_direction}
        {limit_filter}
        {offset_filter}
        """

    result = await database.fetch_all(
        query=query,
        values=dict_without_none(
            {
                "tournament_id": tournament_id,
                "offset": pagination.offset if pagination is not None else None,
                "limit": pagination.limit if pagination is not None else None,
            }
        ),
    )

    return [PlayerWithProfile.model_validate(x) for x in result]


async def get_player_by_id(player_id: PlayerId, tournament_id: TournamentId) -> Player | None:
    query = """
        SELECT *
        FROM players
        WHERE id = :player_id
        AND tournament_id = :tournament_id
    """
    result = await database.fetch_one(
        query=query, values={"player_id": player_id, "tournament_id": tournament_id}
    )
    return Player.model_validate(result) if result is not None else None


async def get_player_count(
    tournament_id: TournamentId,
    *,
    not_in_team: bool = False,
) -> int:
    not_in_team_filter = "AND players.team_id IS NULL" if not_in_team else ""
    query = f"""
        SELECT count(*)
        FROM players
        WHERE players.tournament_id = :tournament_id
        {not_in_team_filter}
        """
    return int(await database.fetch_val(query=query, values={"tournament_id": tournament_id}))


async def sql_delete_player(tournament_id: TournamentId, player_id: PlayerId) -> None:
    query = "DELETE FROM players WHERE id = :player_id AND tournament_id = :tournament_id"
    await database.fetch_one(
        query=query, values={"player_id": player_id, "tournament_id": tournament_id}
    )


async def sql_delete_players_of_tournament(tournament_id: TournamentId) -> None:
    query = "DELETE FROM players WHERE tournament_id = :tournament_id"
    await database.fetch_one(query=query, values={"tournament_id": tournament_id})


async def insert_player(player_body: PlayerBody, tournament_id: TournamentId) -> None:
    # Si ya hay un jugador con cuenta con ese nombre, la fila nace vinculada a su perfil.
    profile_id = await sql_find_profile_id_for_new_player(player_body.name, tournament_id)

    await database.execute(
        query=players.insert(),
        values=PlayerToInsert(
            **player_body.model_dump(),
            created=datetime_utc.now(),
            tournament_id=tournament_id,
            elo_score=START_ELO,
            swiss_score=Decimal("0.0"),
            profile_id=profile_id,
        ).model_dump(),
    )


async def sql_set_player_profile(
    tournament_id: TournamentId, player_id: PlayerId, profile_id: PlayerProfileId | None
) -> None:
    """Vincula (o desvincula, con None) una fila de jugador de un torneo con un perfil."""
    await database.execute(
        query="""
            UPDATE players
            SET profile_id = :profile_id
            WHERE id = :player_id AND tournament_id = :tournament_id
        """,
        values={"profile_id": profile_id, "player_id": player_id, "tournament_id": tournament_id},
    )


async def sql_add_profiles_to_tournament(
    tournament_id: TournamentId, plan: ProfilesPlan, *, active: bool = True
) -> PlayersFromProfilesResult:
    """Aplica el plan de `plan_profiles_for_tournament`, todo o nada.

    Las filas nuevas nacen vinculadas al perfil y con su nombre. Si dos pedidos se cruzan, el
    indice unico (torneo, perfil) evita el duplicado: esa fila simplemente no se cuenta como
    agregada.
    """
    added = 0
    linked = 0

    async with database.transaction():
        for player_id, profile in plan.to_link:
            updated = await database.fetch_val(
                query="""
                    UPDATE players
                    SET profile_id = :profile_id
                    WHERE id = :player_id
                    AND tournament_id = :tournament_id
                    AND profile_id IS NULL
                    RETURNING id
                """,
                values={
                    "profile_id": profile.id,
                    "player_id": player_id,
                    "tournament_id": tournament_id,
                },
            )
            linked += int(updated is not None)

        for profile in plan.to_insert:
            inserted = await database.fetch_val(
                query="""
                    INSERT INTO players (
                        name, active, tournament_id, elo_score, swiss_score, profile_id
                    )
                    VALUES (
                        :name, :active, :tournament_id, :elo_score, :swiss_score, :profile_id
                    )
                    ON CONFLICT (tournament_id, profile_id) WHERE profile_id IS NOT NULL
                    DO NOTHING
                    RETURNING id
                """,
                values={
                    "name": profile.name,
                    "active": active,
                    "tournament_id": tournament_id,
                    "elo_score": float(START_ELO),
                    "swiss_score": 0.0,
                    "profile_id": profile.id,
                },
            )
            added += int(inserted is not None)

    return PlayersFromProfilesResult(added=added, linked=linked, skipped=len(plan.skipped))
