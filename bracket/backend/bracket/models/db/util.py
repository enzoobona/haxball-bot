from __future__ import annotations

import json
from typing import Any

from pydantic import computed_field, field_validator, model_validator

from bracket.logic.ranking.standings import compute_standings
from bracket.models.db.match import Match, MatchWithDetails, MatchWithDetailsDefinitive
from bracket.models.db.round import Round
from bracket.models.db.stage import Stage
from bracket.models.db.stage_item import StageItem, StageType
from bracket.models.db.stage_item_inputs import StageItemInput, StandingRow


class RoundWithMatches(Round):
    matches: list[MatchWithDetailsDefinitive | MatchWithDetails]

    @field_validator("matches", mode="before")
    @staticmethod
    def handle_matches(values: list[Match]) -> list[Match]:
        if values == [None]:
            return []
        return values


class StageItemWithRounds(StageItem):
    rounds: list[RoundWithMatches]
    inputs: list[StageItemInput]
    type_name: str

    @model_validator(mode="before")
    @classmethod
    def fill_type_name(cls, values: Any) -> Any:
        match values["type"]:
            case str() as type_:
                values["type_name"] = type_.lower().capitalize().replace("_", " ")
            case StageType() as type_:
                values["type_name"] = str(type_.value).lower().capitalize().replace("_", " ")

        return values

    @field_validator("rounds", "inputs", mode="before")
    @staticmethod
    def handle_empty_list_elements(values: list[Any] | None) -> list[Any]:
        if values is None:
            return []
        return [value for value in values if value is not None]

    @field_validator("inputs", mode="after")
    @staticmethod
    def sort_inputs_by_slot(values: list[StageItemInput]) -> list[StageItemInput]:
        # Los cruces de eliminación salen de este orden.
        return sorted(values, key=lambda input_: input_.slot)

    def played_matches(self) -> list[MatchWithDetailsDefinitive]:
        return [
            match
            for round_ in self.rounds
            if not round_.is_draft
            for match in round_.matches
            if isinstance(match, MatchWithDetailsDefinitive) and match.played
        ]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def standings(self) -> list[StandingRow]:
        return compute_standings(self.inputs, self.played_matches())


class StageWithStageItems(Stage):
    stage_items: list[StageItemWithRounds]

    @field_validator("stage_items", mode="before")
    @staticmethod
    def handle_stage_items(values: list[StageItemWithRounds]) -> list[StageItemWithRounds]:
        if isinstance(values, str):
            values_json = json.loads(values)
            if values_json == [None]:
                return []
            return values_json

        return values
