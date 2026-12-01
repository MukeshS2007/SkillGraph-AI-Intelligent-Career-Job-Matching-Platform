from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.dependencies import check_resource_ownership, get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, MessageResponse, Token
from app.schemas.user import PasswordChangeRequest, UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(
    user_in: UserCreate,
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """
    Registers a new user, hashes password with Argon2id, and issues a JWT token.
    """
    user = AuthService.register_user(db=db, user_in=user_in)
    return AuthService.generate_token_for_user(user)


@router.post(
    "/login",
    response_model=Token,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user via JSON payload",
)
def login_json(
    credentials: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """
    Authenticates a user using email and password, returning a JWT access token.
    """
    user = AuthService.authenticate_user(
        db=db,
        email=credentials.email,
        password=credentials.password,
    )
    return AuthService.generate_token_for_user(user)


@router.post(
    "/login/oauth",
    response_model=Token,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user via OAuth2 Form (Swagger UI compatible)",
)
def login_oauth(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """
    OAuth2 compatible token login for FastAPI interactive documentation.
    """
    user = AuthService.authenticate_user(
        db=db,
        email=form_data.username,
        password=form_data.password,
    )
    return AuthService.generate_token_for_user(user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Logout user session",
)
def logout(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> MessageResponse:
    """
    Stateless JWT logout endpoint. Notifies client to clear stored token.
    """
    return MessageResponse(
        message="Successfully logged out.",
        success=True,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current authenticated user profile",
)
def read_current_user(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """
    Returns the profile of the currently authenticated user.
    """
    return current_user


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change user password",
)
def change_password(
    password_data: PasswordChangeRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> MessageResponse:
    """
    Verifies current password and updates to a new Argon2-hashed password.
    """
    AuthService.change_password(
        db=db,
        user=current_user,
        current_password=password_data.current_password,
        new_password=password_data.new_password,
    )
    return MessageResponse(
        message="Password updated successfully.",
        success=True,
    )


@router.get(
    "/demo-ownership/{resource_owner_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Demonstrates resource ownership enforcement",
)
def demo_ownership_guard(
    resource_owner_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> MessageResponse:
    """
    Guarantees user-specific resource isolation.
    If resource_owner_id != current_user.id, returns HTTP 404.
    """
    check_resource_ownership(resource_owner_id, current_user.id)
    return MessageResponse(
        message=f"Access granted: Resource belongs to user {current_user.email}",
        success=True,
    )
