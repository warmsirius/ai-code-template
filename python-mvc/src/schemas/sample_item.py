from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SampleItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price_cents: int = Field(default=0, ge=0)


class SampleItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    price_cents: int | None = Field(default=None, ge=0)


class SampleItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_cents: int
    created_at: datetime
