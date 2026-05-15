from datetime import datetime

from pydantic import BaseModel, Field


class InteractionResponse(BaseModel):
    """Record of a user's interaction with a movie."""

    id: int = Field(description="Unique interaction ID.")
    user_id: int = Field(description="ID of the user who performed the interaction.")
    movie_id: int = Field(description="ID of the movie the interaction targets.")
    interaction_type: str = Field(
        description="Type of interaction. One of: `like`, `watchlist`, `rating`.",
        json_schema_extra={"example": "rating"},
    )
    rating_value: float | None = Field(
        description="Rating value (1.0–5.0). Only present when `interaction_type` is `rating`.",
        json_schema_extra={"example": 4.5},
    )
    created_at: datetime = Field(description="Timestamp of when the interaction was recorded.")

    model_config = {"from_attributes": True}


class RatingCreate(BaseModel):
    """Payload for rating a movie."""

    rating_value: float = Field(
        description="Rating score between 1.0 and 5.0. Supports half-points (e.g. 3.5).",
        ge=1.0,
        le=5.0,
        json_schema_extra={"example": 4.0},
    )
