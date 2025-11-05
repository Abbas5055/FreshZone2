from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from datetime import timedelta

from ...database import get_db, redis_service
from ...services.auth_service import AuthService
from ...models import User
from ...config import settings
from ...schemas.auth import (
    FirebaseLoginRequest,
    AuthResponse,
    UserProfileResponse,
    UserProfileUpdate,
    MessageResponse
)

router = APIRouter()
security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Dependency to get current authenticated user"""
    auth_service = AuthService(db)
    user = await auth_service.get_current_user(credentials.credentials)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

@router.post("/firebase", response_model=AuthResponse)
async def firebase_authenticate(
    request: FirebaseLoginRequest,
    http_request: Request,
    db: Session = Depends(get_db)
):
    """Authenticate with Firebase ID token"""
    auth_service = AuthService(db)

    # Extract device info
    device_info = {
        "user_agent": http_request.headers.get("user-agent"),
        "ip_address": http_request.client.host
    }

    try:
        result = await auth_service.authenticate_user(
            id_token=request.id_token,
            device_info=device_info
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )

@router.get("/me", response_model=UserProfileResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile"""
    return UserProfileResponse(
        id=str(current_user.id),
        email=current_user.email,
        phone=current_user.phone,
        full_name=current_user.full_name,
        profile_image_url=current_user.profile_image_url,
        bio=current_user.bio,
        community_score=current_user.community_score,
        innovation_contributions=current_user.innovation_contributions,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )

@router.put("/profile", response_model=UserProfileResponse)
async def update_user_profile(
    profile_update: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update current user profile"""
    auth_service = AuthService(db)

    update_data = profile_update.dict(exclude_unset=True)
    updated_user = await auth_service.update_user_profile(current_user.id, update_data)

    return UserProfileResponse(
        id=str(updated_user.id),
        email=updated_user.email,
        phone=updated_user.phone,
        full_name=updated_user.full_name,
        profile_image_url=updated_user.profile_image_url,
        bio=updated_user.bio,
        community_score=updated_user.community_score,
        innovation_contributions=updated_user.innovation_contributions,
        is_active=updated_user.is_active,
        created_at=updated_user.created_at,
        updated_at=updated_user.updated_at
    )

@router.post("/logout", response_model=MessageResponse)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """Logout current user"""
    auth_service = AuthService(db)

    success = await auth_service.logout_user(credentials.credentials)
    if success:
        return MessageResponse(message="Successfully logged out")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to logout"
        )

@router.post("/refresh", response_model=AuthResponse)
async def refresh_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """Refresh access token"""
    auth_service = AuthService(db)

    # Verify current token and get user data
    session_data = await auth_service.verify_token(credentials.credentials)
    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

    # Create new token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    new_token = auth_service.create_access_token(
        data={
            "sub": session_data["user_id"],
            "firebase_uid": session_data["firebase_uid"]
        },
        expires_delta=access_token_expires
    )

    # Update session in Redis
    await redis_service.set_session(new_token, session_data)

    return AuthResponse(
        access_token=new_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=session_data
    )