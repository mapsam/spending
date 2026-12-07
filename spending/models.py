
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    merchant: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    amount: Decimal = Field(allow_inf_nan=False)
    card_last_four: str | None = Field(
        default=None,
        pattern=r"^[0-9]{4}$",
    )


class Statement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str | None = None
    card_last_four: str | None = Field(
        default=None,
        pattern=r"^[0-9]{4}$",
    )
    transactions: list[Transaction]


class AnonymizedTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: date
    merchant: str
    description: str
    amount: Decimal
    card_id: str | None = None
