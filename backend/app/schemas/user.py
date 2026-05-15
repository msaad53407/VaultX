from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """Payload for registering a new user."""

    email: EmailStr = Field(description="User email address. Must be a valid email format.")
    password: str = Field(description="Plain-text password. Will be hashed with bcrypt before storage.", min_length=6)


class UserResponse(BaseModel):
    """Public user profile returned after register/login."""

    id: int = Field(description="Unique user ID assigned by the database.")
    email: str | None = Field(description="User email. Null for seed/ghost users imported from MovieLens.")
    is_seed: bool = Field(description="Whether this is a MovieLens seed user (ghost) or a real registered user.")

    model_config = {"from_attributes": True}


class Token(BaseModel):
    """JWT token returned on successful authentication."""

    access_token: str = Field(description="JWT access token. Pass as `Authorization: Bearer <token>` in subsequent requests.")
    token_type: str = Field(default="bearer", description="Token type. Always `bearer`.")
    user: UserResponse = Field(description="The authenticated user's profile.")


class LoginRequest(BaseModel):
    """Payload for logging in as an existing user."""

    email: EmailStr = Field(description="Registered email address.")
    password: str = Field(description="Account password.")
