from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.auth import get_current_user, unauthorized
from app.db.database import SessionDependency
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password, verify_unknown_password

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: SessionDependency) -> TokenResponse:
    user = session.scalar(select(UserRow).where(UserRow.username == payload.username))
    if user is None:
        verify_unknown_password(payload.password)
        raise unauthorized()
    valid = verify_password(payload.password, user.hashed_password)
    if not valid or not user.is_active:
        raise unauthorized()
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[UserRow, Depends(get_current_user)]) -> UserRow:
    return user