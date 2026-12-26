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


async def copy_image(filename: str | None, source_folder: str, target_folder: str) -> str | None:
    """Duplica una imagen subida: borrar o cambiar el original no afecta a la copia."""
    if filename is None:
        return None

    source = STATIC_ROOT / source_folder / filename
    if not source.is_file() and not await restore_uploaded_file(f"{source_folder}/{filename}"):
        return None

    async with aiofiles.open(source, "rb") as f:
        content = await f.read()

    copy_name = f"{uuid4()}{source.suffix}"
    await save_uploaded_file(f"static/{target_folder}/{copy_name}", content)
    return copy_name
