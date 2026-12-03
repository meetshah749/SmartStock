"""Validated assistant request contracts, independent of HTTP routing."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

RiskProfile = Literal["conservative", "balanced", "growth"]
InvestmentHorizon = Literal["short", "medium", "long"]


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=5000)


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation: list[ConversationTurn] = Field(default_factory=list, max_length=8)
    risk_profile: RiskProfile | None = None
    investment_horizon: InvestmentHorizon | None = None

    @model_validator(mode="after")
    def validate_total_size(self) -> Self:
        if len(self.message) + sum(len(turn.content) for turn in self.conversation) > 8000:
            raise ValueError("Combined message and conversation must not exceed 8000 characters")
        return self
