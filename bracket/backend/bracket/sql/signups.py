"""Inscripciones individuales a un torneo."""

from bracket.database import database
from bracket.models.db.features import Signup, SignupSettingsBody, SignupStatus
from bracket.utils.id_types import PlayerProfileId, TournamentId

_SELECT = """
    SELECT ts.id, ts.profile_id, pp.name, ts.status, ts.created
    FROM tournament_signups AS ts
    JOIN player_profiles AS pp ON pp.id = ts.profile_id
    WHERE ts.tournament_id = :tournament_id
"""


async def sql_get_signups(tournament_id: TournamentId) -> list[Signup]:
    rows = await database.fetch_all(
        query=f"{_SELECT} ORDER BY ts.created, ts.id", values={"tournament_id": tournament_id}
    )
    return [Signup.model_validate(dict(row._mapping)) for row in rows]


async def sql_get_signup(
    tournament_id: TournamentId,
    *,
    signup_id: int | None = None,
    profile_id: PlayerProfileId | None = None,
) -> Signup | None:
    condition, key, value = (
        ("ts.id = :signup_id", "signup_id", signup_id)
        if signup_id is not None
        else ("ts.profile_id = :profile_id", "profile_id", profile_id)
    )
    row = await database.fetch_one(
        query=f"{_SELECT} AND {condition}",
        values={"tournament_id": tournament_id, key: value},
    )
    return None if row is None else Signup.model_validate(dict(row._mapping))


async def sql_create_signup(
    tournament_id: TournamentId, profile_id: PlayerProfileId, status: SignupStatus
) -> None:
    await database.execute(
        query="""
            INSERT INTO tournament_signups (tournament_id, profile_id, status)
            VALUES (:tournament_id, :profile_id, :status)
            ON CONFLICT (tournament_id, profile_id) DO NOTHING
        """,
        values={"tournament_id": tournament_id, "profile_id": profile_id, "status": status},
    )


async def sql_set_signup_status(signup_id: int, status: SignupStatus) -> None:
    await database.execute(
        query="UPDATE tournament_signups SET status = :status WHERE id = :signup_id",
        values={"signup_id": signup_id, "status": status},
    )


async def sql_delete_signup(tournament_id: TournamentId, profile_id: PlayerProfileId) -> None:
    await database.execute(
        query="""
            DELETE FROM tournament_signups
            WHERE tournament_id = :tournament_id AND profile_id = :profile_id
        """,
        values={"tournament_id": tournament_id, "profile_id": profile_id},
    )


async def sql_count_confirmed_signups(tournament_id: TournamentId) -> int:
    return int(
        await database.fetch_val(
            query="""
                SELECT COUNT(*) FROM tournament_signups
                WHERE tournament_id = :tournament_id AND status = 'CONFIRMED'
            """,
            values={"tournament_id": tournament_id},
        )
    )


async def sql_get_signup_settings(tournament_id: TournamentId) -> SignupSettingsBody:
    row = await database.fetch_one(
        query="""
            SELECT signup_enabled, signup_capacity, signup_closes_at, announcement
            FROM tournaments WHERE id = :tournament_id
        """,
        values={"tournament_id": tournament_id},
    )
    assert row is not None
    return SignupSettingsBody.model_validate(dict(row._mapping))


async def sql_update_signup_settings(
    tournament_id: TournamentId, body: SignupSettingsBody
) -> None:
    await database.execute(
        query="""
            UPDATE tournaments
            SET signup_enabled = :signup_enabled,
                signup_capacity = :signup_capacity,
                signup_closes_at = :signup_closes_at,
                announcement = :announcement
            WHERE id = :tournament_id
        """,
        values={"tournament_id": tournament_id, **body.model_dump()},
    )
