from typing import Any

from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Table,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import declarative_base  # type: ignore[attr-defined]
from sqlalchemy.sql.sqltypes import BigInteger, Boolean, DateTime, Enum, Float, Text

Base = declarative_base()
metadata = Base.metadata
DateTimeTZ = DateTime(timezone=True)

clubs = Table(
    "clubs",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True, autoincrement=True),
    Column("name", String, nullable=False, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
)

tournaments = Table(
    "tournaments",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", String, nullable=False, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("start_time", DateTimeTZ, nullable=False),
    Column("club_id", BigInteger, ForeignKey("clubs.id"), index=True, nullable=False),
    Column("dashboard_public", Boolean, nullable=False),
    Column("logo_path", String, nullable=True),
    Column("dashboard_endpoint", String, nullable=True, index=True, unique=True),
    Column("players_can_be_in_multiple_teams", Boolean, nullable=False, server_default="f"),
    Column("auto_assign_courts", Boolean, nullable=False, server_default="f"),
    Column("duration_minutes", Integer, nullable=False, server_default="15"),
    Column("margin_minutes", Integer, nullable=False, server_default="5"),
    Column(
        "status",
        Enum(
            "OPEN",
            "ARCHIVED",
            name="tournament_status",
        ),
        nullable=False,
        server_default="OPEN",
        index=True,
    ),
    # Estreno e inscripción individual. signup_capacity NULL = sin cupo.
    Column("signup_enabled", Boolean, nullable=False, server_default="f"),
    Column("signup_capacity", Integer, nullable=True),
    Column("signup_closes_at", DateTimeTZ, nullable=True),
    Column("announcement", Text, nullable=True),
)

stages = Table(
    "stages",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", String, nullable=False, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("tournament_id", BigInteger, ForeignKey("tournaments.id"), index=True, nullable=False),
    Column("is_active", Boolean, nullable=False, server_default="false"),
)

stage_items = Table(
    "stage_items",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", Text, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("stage_id", BigInteger, ForeignKey("stages.id"), index=True, nullable=False),
    Column("team_count", Integer, nullable=False),
    Column("ranking_id", BigInteger, ForeignKey("rankings.id"), nullable=False),
    Column(
        "type",
        Enum(
            "SINGLE_ELIMINATION",
            "SWISS",
            "ROUND_ROBIN",
            name="stage_type",
        ),
        nullable=False,
    ),
)

stage_item_inputs = Table(
    "stage_item_inputs",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("slot", Integer, nullable=False),
    Column("tournament_id", BigInteger, ForeignKey("tournaments.id"), index=True, nullable=False),
    Column(
        "stage_item_id",
        BigInteger,
        ForeignKey("stage_items.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    ),
    Column("team_id", BigInteger, ForeignKey("teams.id"), nullable=True),
    Column("winner_from_stage_item_id", BigInteger, ForeignKey("stage_items.id"), nullable=True),
    Column("winner_position", Integer, nullable=True),
    Column("points", Float, nullable=False, server_default="0"),
    Column("wins", Integer, nullable=False, server_default="0"),
    Column("draws", Integer, nullable=False, server_default="0"),
    Column("losses", Integer, nullable=False, server_default="0"),
    UniqueConstraint("stage_item_id", "team_id"),
    UniqueConstraint("stage_item_id", "winner_from_stage_item_id", "winner_position"),
)

rounds = Table(
    "rounds",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", Text, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("is_draft", Boolean, nullable=False),
    Column("stage_item_id", BigInteger, ForeignKey("stage_items.id"), nullable=False),
)


matches = Table(
    "matches",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("start_time", DateTimeTZ, nullable=True),
    Column("played", Boolean, nullable=False, server_default="false"),
    Column("duration_minutes", Integer, nullable=True),
    Column("margin_minutes", Integer, nullable=True),
    Column("custom_duration_minutes", Integer, nullable=True),
    Column("custom_margin_minutes", Integer, nullable=True),
    Column("round_id", BigInteger, ForeignKey("rounds.id"), nullable=False),
    Column("stage_item_input1_id", BigInteger, ForeignKey("stage_item_inputs.id"), nullable=True),
    Column("stage_item_input2_id", BigInteger, ForeignKey("stage_item_inputs.id"), nullable=True),
    Column("stage_item_input1_conflict", Boolean, nullable=False),
    Column("stage_item_input2_conflict", Boolean, nullable=False),
    Column(
        "stage_item_input1_winner_from_match_id",
        BigInteger,
        ForeignKey("matches.id"),
        nullable=True,
    ),
    Column(
        "stage_item_input2_winner_from_match_id",
        BigInteger,
        ForeignKey("matches.id"),
        nullable=True,
    ),
    Column("court_id", BigInteger, ForeignKey("courts.id"), nullable=True),
    Column("stage_item_input1_score", Integer, nullable=False),
    Column("stage_item_input2_score", Integer, nullable=False),
    Column("position_in_schedule", Integer, nullable=True),
)

teams = Table(
    "teams",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", String, nullable=False, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("tournament_id", BigInteger, ForeignKey("tournaments.id"), index=True, nullable=False),
    Column("active", Boolean, nullable=False, index=True, server_default="t"),
    Column("elo_score", Float, nullable=False, server_default="0"),
    Column("swiss_score", Float, nullable=False, server_default="0"),
    Column("wins", Integer, nullable=False, server_default="0"),
    Column("draws", Integer, nullable=False, server_default="0"),
    Column("losses", Integer, nullable=False, server_default="0"),
    Column("logo_path", String, nullable=True),
    Column("shirt_color_1", String, nullable=True),
    Column("shirt_color_2", String, nullable=True),
    Column("shirt_color_3", String, nullable=True),
    Column("shirt_text_color", String, nullable=True),
    Column("shirt_angle", Integer, nullable=False, server_default="180"),
    Column("emoji", String, nullable=True),
    Column(
        "catalog_team_id",
        BigInteger,
        ForeignKey("catalog_teams.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    ),
)

players = Table(
    "players",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", String, nullable=False, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column(
        "tournament_id",
        BigInteger,
        ForeignKey("tournaments.id"),
        index=True,
        nullable=False,
    ),
    Column("elo_score", Float, nullable=False),
    Column("swiss_score", Float, nullable=False),
    Column("wins", Integer, nullable=False, server_default="0"),
    Column("draws", Integer, nullable=False, server_default="0"),
    Column("losses", Integer, nullable=False, server_default="0"),
    Column("goals", Integer, nullable=False, server_default="0"),
    Column("assists", Integer, nullable=False, server_default="0"),
    Column("active", Boolean, nullable=False, index=True, server_default="t"),
    # Jugador con cuenta (perfil) al que pertenece esta fila del torneo. NULL = jugador sin cuenta.
    Column(
        "profile_id",
        BigInteger,
        ForeignKey("player_profiles.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    ),
    # Un perfil no puede tener dos filas en el mismo torneo.
    Index(
        "ix_players_tournament_profile",
        "tournament_id",
        "profile_id",
        unique=True,
        postgresql_where=text("profile_id IS NOT NULL"),
    ),
)

users = Table(
    "users",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("email", String, nullable=False, index=True, unique=True),
    Column("name", String, nullable=False),
    Column("password_hash", String, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column(
        "account_type",
        Enum(
            "REGULAR",
            "DEMO",
            name="account_type",
        ),
        nullable=False,
    ),
    Column(
        "role",
        Enum(
            "ADMIN",
            "USER",
            name="user_role",
        ),
        nullable=False,
        server_default="USER",
    ),
)

# Jugador con cuenta: un perfil por usuario, con su propio id y stats acumuladas entre torneos.
player_profiles = Table(
    "player_profiles",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True, autoincrement=True),
    Column("user_id", BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("name", String, nullable=False),
    # Nombre normalizado (sin tildes, en minusculas): es lo que se compara y se reserva.
    Column("name_key", String, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("user_id"),
    UniqueConstraint("name_key"),
)

# `auth` de Haxball (clave estable por navegador) vinculados a un perfil.
haxball_identities = Table(
    "haxball_identities",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True, autoincrement=True),
    Column(
        "profile_id",
        BigInteger,
        ForeignKey("player_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("auth", String, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("auth"),
)

# Codigos de un solo uso para vincular un navegador. Solo se guarda el hash.
haxball_link_codes = Table(
    "haxball_link_codes",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True, autoincrement=True),
    Column(
        "user_id",
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("code_hash", String, nullable=False),
    Column("expires_at", DateTimeTZ, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("code_hash"),
)

users_x_clubs = Table(
    "users_x_clubs",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("club_id", BigInteger, ForeignKey("clubs.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column(
        "relation",
        Enum(
            "OWNER",
            "COLLABORATOR",
            name="user_x_club_relation",
        ),
        nullable=False,
        default="OWNER",
    ),
)

players_x_teams = Table(
    "players_x_teams",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("player_id", BigInteger, ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
    Column("team_id", BigInteger, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
)

courts = Table(
    "courts",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("name", Text, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("tournament_id", BigInteger, ForeignKey("tournaments.id"), nullable=False, index=True),
)

rankings = Table(
    "rankings",
    metadata,
    Column("id", BigInteger, primary_key=True, index=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    Column("tournament_id", BigInteger, ForeignKey("tournaments.id"), nullable=False, index=True),
    Column("position", Integer, nullable=False),
    Column("win_points", Float, nullable=False),
    Column("draw_points", Float, nullable=False),
    Column("loss_points", Float, nullable=False),
    Column("add_score_points", Boolean, nullable=False),
)

match_player_stats = Table(
    "match_player_stats",
    metadata,
    Column(
        "id",
        BigInteger,
        primary_key=True,
        index=True,
        autoincrement=True,
    ),
    Column(
        "match_id",
        BigInteger,
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "player_id",
        BigInteger,
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "team_id",
        BigInteger,
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column(
        "goals",
        Integer,
        nullable=False,
        server_default="0",
    ),
    Column(
        "assists",
        Integer,
        nullable=False,
        server_default="0",
    ),
    UniqueConstraint("match_id", "player_id"),
)

# Copia en la base de datos de los logos subidos (ver `bracket/logic/uploaded_files.py`).
# En hostings con disco efímero (p. ej. el plan gratuito de Render) la carpeta `static/` se
# vacía en cada reinicio; con esta tabla el archivo se restaura solo al pedirlo.
uploaded_files = Table(
    "uploaded_files",
    metadata,
    Column("path", String, primary_key=True),
    Column("data", LargeBinary, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
)


def _fk(name: str, target: str, ondelete: str = "CASCADE", **kwargs: Any) -> "Column[Any]":
    return Column(name, BigInteger, ForeignKey(target, ondelete=ondelete), **kwargs)


# Catálogo de clubes y selecciones. `club_id` es la organización que lo administra.
catalog_teams = Table(
    "catalog_teams",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    _fk("club_id", "clubs.id", nullable=False, index=True),
    Column("name", String, nullable=False),
    Column("kind", Enum("CLUB", "NATIONAL", name="catalog_team_kind"), nullable=False),
    Column("emoji", String, nullable=True),
    Column("image_path", String, nullable=True),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("club_id", "name"),
)

# Inscripciones individuales. El orden de la lista de espera sale de `created`.
tournament_signups = Table(
    "tournament_signups",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    _fk("tournament_id", "tournaments.id", nullable=False, index=True),
    _fk("profile_id", "player_profiles.id", nullable=False, index=True),
    Column(
        "status",
        Enum("PENDING", "CONFIRMED", "WAITLIST", "REJECTED", name="signup_status"),
        nullable=False,
        server_default="PENDING",
    ),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("tournament_id", "profile_id"),
)

# Configuración del asistente de grupos + copa.
group_cup_settings = Table(
    "group_cup_settings",
    metadata,
    _fk("tournament_id", "tournaments.id", primary_key=True, autoincrement=False),
    _fk("group_stage_id", "stages.id", nullable=False),
    _fk("cup_stage_id", "stages.id", nullable=False),
    Column("qualifiers_per_group", Integer, nullable=False),
    Column("best_thirds", Integer, nullable=False, server_default="0"),
    Column("advanced_at", DateTimeTZ, nullable=True),
)

# Podio. El goleador se calcula. `third_place_team_id` queda reservado para más adelante.
tournament_results = Table(
    "tournament_results",
    metadata,
    _fk("tournament_id", "tournaments.id", primary_key=True, autoincrement=False),
    _fk("champion_team_id", "teams.id", "SET NULL", nullable=True),
    _fk("runner_up_team_id", "teams.id", "SET NULL", nullable=True),
    _fk("third_place_team_id", "teams.id", "SET NULL", nullable=True),
    Column("decided_at", DateTimeTZ, nullable=False, server_default=func.now()),
)

# Prode: pronóstico de cada cuenta para cada partido. Los puntos no se guardan: se calculan con
# el resultado actual, así que corregir un resultado corrige la tabla sola.
prode_predictions = Table(
    "prode_predictions",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    _fk("match_id", "matches.id", nullable=False, index=True),
    _fk("user_id", "users.id", nullable=False, index=True),
    Column("score1", Integer, nullable=False),
    Column("score2", Integer, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("match_id", "user_id"),
)

# Figura del partido: un voto por persona y partido. `voter_key` es "user:<id>" o, para quien
# vota desde la sala sin cuenta, "auth:<hash>".
mvp_votes = Table(
    "mvp_votes",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    _fk("match_id", "matches.id", nullable=False, index=True),
    _fk("player_id", "players.id", nullable=False),
    Column("voter_key", String, nullable=False),
    Column("created", DateTimeTZ, nullable=False, server_default=func.now()),
    UniqueConstraint("match_id", "voter_key"),
)

# Momentos de cada partido que importan a los viewers: cuándo se cerró el prode (arrancó el
# partido) y cuándo terminó (abre la votación de la figura).
match_fan_state = Table(
    "match_fan_state",
    metadata,
    _fk("match_id", "matches.id", primary_key=True, autoincrement=False),
    Column("predictions_closed_at", DateTimeTZ, nullable=True),
    Column("finished_at", DateTimeTZ, nullable=True),
)

# Lo último que informó el bot del partido que se está jugando. Si deja de actualizarse, el
# partido deja de mostrarse en vivo.
match_live = Table(
    "match_live",
    metadata,
    _fk("match_id", "matches.id", primary_key=True, autoincrement=False),
    Column("score1", Integer, nullable=False),
    Column("score2", Integer, nullable=False),
    Column("phase", String, nullable=False),
    Column("clock_seconds", Integer, nullable=False),
    Column("half_seconds", Integer, nullable=False),
    Column("running", Boolean, nullable=False),
    Column("updated_at", DateTimeTZ, nullable=False, server_default=func.now()),
)
