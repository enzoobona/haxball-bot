from typing import Literal

from heliclockter import datetime_utc
from pydantic import BaseModel, Field

from bracket.models.db.shared import BaseModelORM

CatalogKind = Literal["CLUB", "NATIONAL"]
SignupStatus = Literal["PENDING", "CONFIRMED", "WAITLIST", "REJECTED"]


class LeaderboardRow(BaseModelORM):
    profile_id: int
    name: str
    titles: int = 0
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals: int = 0
    assists: int = 0

class LeaderboardTournament(BaseModelORM):
    id: int
    name: str

class CatalogTeamBody(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    kind: CatalogKind
    emoji: str | None = Field(None, max_length=8)


class CatalogTeam(CatalogTeamBody, BaseModelORM):
    id: int
    club_id: int
    image_path: str | None = None
    tournament_count: int = 0


class SignupSettingsBody(BaseModel):
    signup_enabled: bool
    signup_capacity: int | None = Field(None, ge=1)
    signup_closes_at: datetime_utc | None = None
    announcement: str | None = Field(None, max_length=2000)


class Signup(BaseModelORM):
    id: int
    profile_id: int
    name: str
    status: SignupStatus
    created: datetime_utc


class SignupStatusBody(BaseModel):
    status: SignupStatus


class Premiere(BaseModelORM):
    tournament_id: int
    name: str
    start_time: datetime_utc
    dashboard_endpoint: str | None = None
    logo_path: str | None = None
    announcement: str | None = None
    signup_open: bool = False
    signup_capacity: int | None = None
    confirmed_count: int = 0


class GroupsCupBody(BaseModel):
    group_count: int = Field(ge=2, le=16)
    qualifiers_per_group: int = Field(ge=1, le=8)
    best_thirds: int = Field(0, ge=0)
    team_ids: list[int]


class GroupsCupStatus(BaseModel):
    group_stage_id: int
    cup_stage_id: int
    qualifiers_per_group: int
    best_thirds: int
    advanced: bool
    pending_matches: int


class TeamSummary(BaseModelORM):
    id: int
    name: str
    emoji: str | None = None
    logo_path: str | None = None


class TopScorer(BaseModelORM):
    player_id: int
    name: str
    goals: int


class TournamentResult(BaseModelORM):
    champion: TeamSummary | None = None
    runner_up: TeamSummary | None = None
    top_scorer: TopScorer | None = None


class MatchSummary(BaseModelORM):
    match_id: int
    start_time: datetime_utc | None = None
    team1: TeamSummary | None = None
    team2: TeamSummary | None = None
    score1: int = 0
    score2: int = 0


class TournamentOverview(BaseModelORM):
    next_match: MatchSummary | None = None
    latest_results: list[MatchSummary] = []
    top_scorers: list[TopScorer] = []
    result: TournamentResult = TournamentResult()


class Home(BaseModelORM):
    current_tournament: Premiere | None = None
    next_premiere: Premiere | None = None
    leaderboard: list[LeaderboardRow] = []


class CatalogSelectionBody(BaseModel):
    catalog_team_ids: list[int] = Field(min_length=1, max_length=100)
