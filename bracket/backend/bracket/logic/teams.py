from uuid import uuid4

import aiofiles

from bracket.logic.uploaded_files import STATIC_ROOT, restore_uploaded_file, save_uploaded_file
from bracket.sql.teams import get_team_by_id
from bracket.utils.id_types import TeamId, TournamentId


async def get_team_logo_path(tournament_id: TournamentId, team_id: TeamId) -> str | None:
    team = await get_team_by_id(team_id, tournament_id)
    logo_path = (
        f"static/team-logos/{team.logo_path}"
        if team is not None and team.logo_path is not None
        else None  # pylint: disable=line-too-long
    )
    return logo_path


async def copy_team_logo(logo_path: str | None) -> str | None:
    """Duplica el archivo del logo: borrar o cambiar el original no afecta a la copia."""
    if logo_path is None:
        return None

    source = STATIC_ROOT / "team-logos" / logo_path
    if not source.is_file() and not await restore_uploaded_file(f"team-logos/{logo_path}"):
        return None

    async with aiofiles.open(source, "rb") as f:
        content = await f.read()

    filename = f"{uuid4()}{source.suffix}"
    await save_uploaded_file(f"static/team-logos/{filename}", content)
    return filename
