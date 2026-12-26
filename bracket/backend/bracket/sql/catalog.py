from typing import Any

from bracket.database import database
from bracket.models.db.features import CatalogTeam, CatalogTeamBody
from bracket.utils.id_types import TournamentId

_SELECT = """
    SELECT c.*, (
        SELECT count(DISTINCT t.tournament_id) FROM teams t WHERE t.catalog_team_id = c.id
    ) AS tournament_count
    FROM catalog_teams c
"""


async def sql_get_catalog_teams(
    ids: list[int] | None = None, missing_in: TournamentId | None = None
) -> list[CatalogTeam]:
    """Todos los equipos generales. `missing_in` deja solo los que no están en ese torneo."""
    conditions, values = [], dict[str, Any]()
    if ids is not None:
        conditions.append("c.id = any(:ids)")
        values["ids"] = ids
    if missing_in is not None:
        conditions.append(
            """NOT EXISTS (
                SELECT 1 FROM teams t
                WHERE t.tournament_id = :tournament_id
                AND (t.catalog_team_id = c.id OR lower(t.name) = lower(c.name))
            )"""
        )
        values["tournament_id"] = missing_in

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    rows = await database.fetch_all(f"{_SELECT} {where} ORDER BY lower(c.name)", values=values)
    return [CatalogTeam.model_validate(dict(row._mapping)) for row in rows]


async def sql_catalog_name_taken(name: str, except_id: int | None = None) -> bool:
    return bool(
        await database.fetch_val(
            """
            SELECT count(*) FROM catalog_teams
            WHERE lower(name) = lower(:name) AND id IS DISTINCT FROM CAST(:except_id AS BIGINT)
            """,
            values={"name": name, "except_id": except_id},
        )
    )


async def sql_insert_catalog_team(club_id: int, body: CatalogTeamBody) -> int:
    created = await database.fetch_val(
        """
        INSERT INTO catalog_teams (club_id, name, kind, emoji)
        VALUES (:club_id, :name, :kind, :emoji)
        RETURNING id
        """,
        values={
            "club_id": club_id,
            "name": body.name,
            "kind": body.kind,
            "emoji": body.emoji,
        },
    )
    return int(created)
