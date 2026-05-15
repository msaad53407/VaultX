from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db
from app.schemas.user import LoginRequest, Token, UserCreate
from app.services.auth_service import login_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    response_description="JWT token + user profile. Save the `access_token` and send it as `Authorization: Bearer <token>`.",
)
async def register(body: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Create a new user account and return a JWT token immediately.

    - **email** must be a valid email format and **unique** (409 if already taken)
    - **password** is hashed with bcrypt before storage (min 6 characters)
    - The returned `access_token` can be used right away — no email verification needed
    """
    try:
        return await register_user(db, body.email, body.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT if "already registered" in str(e) else status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/login",
    response_model=Token,
    summary="Log in as an existing user",
    response_description="JWT token + user profile. Use the `access_token` to authenticate subsequent requests.",
)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """
    Authenticate with email + password and receive a JWT token.

    - Returns **401** if the email doesn't exist or the password is wrong
    - The token expires after `ACCESS_TOKEN_EXPIRE_MINUTES` (configurable, default 60 min)
    """
    try:
        return await login_user(db, body.email, body.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
