"""Como se suman jugadores con cuenta (perfiles) a un torneo.

Nada de esto toca la base de datos: decide que hacer con cada perfil y despues lo aplica
`sql_add_profiles_to_tournament`. Asi la regla es facil de probar y el limite de jugadores
de la suscripcion se puede chequear antes de escribir nada.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from bracket.logic.haxball_identity import normalize_player_name
from bracket.models.db.player import Player
from bracket.models.db.profile import PlayerProfile
from bracket.utils.id_types import PlayerId


@dataclass
class ProfilesPlan:
    # Perfiles que todavia no estan en el torneo: se crea una fila nueva para cada uno.
    to_insert: list[PlayerProfile] = field(default_factory=list)
    # Filas cargadas a mano (sin cuenta) cuyo nombre coincide con el del perfil: se vinculan
    # en vez de duplicar al jugador.
    to_link: list[tuple[PlayerId, PlayerProfile]] = field(default_factory=list)
    # Perfiles que ya estaban en el torneo.
    skipped: list[PlayerProfile] = field(default_factory=list)


def plan_profiles_for_tournament(
    existing_players: Sequence[Player], profiles: Sequence[PlayerProfile]
) -> ProfilesPlan:
    already_in_tournament = {
        player.profile_id for player in existing_players if player.profile_id is not None
    }

    unlinked_by_name: dict[str, PlayerId] = {}
    for player in sorted(existing_players, key=lambda player: player.id):
        if player.profile_id is None:
            unlinked_by_name.setdefault(normalize_player_name(player.name), player.id)

    plan = ProfilesPlan()
    seen: set[int] = set()

    for profile in profiles:
        if profile.id in seen:
            continue
        seen.add(profile.id)

        if profile.id in already_in_tournament:
            plan.skipped.append(profile)
        elif profile.name_key in unlinked_by_name:
            plan.to_link.append((unlinked_by_name.pop(profile.name_key), profile))
        else:
            plan.to_insert.append(profile)

    return plan
