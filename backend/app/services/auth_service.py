import json
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from jose import JWTError, jwt
import firebase_admin
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials

from ..models import User, UserSession
from ..config import settings
from ..database import redis_service

# Initialize Firebase Admin
try:
    if not firebase_admin._apps:
        if settings.FIREBASE_SERVICE_ACCOUNT_KEY:
            cred = credentials.Certificate(json.loads(settings.FIREBASE_SERVICE_ACCOUNT_KEY))
        else:
            # For development - use default credentials
            cred = credentials.ApplicationDefault()
        firebase_admin.initialize_app(cred, {
            'projectId': settings.FIREBASE_PROJECT_ID,
        })
except Exception as e:
    print(f"Firebase initialization error: {e}")

class AuthService:

    def __init__(self, db: Session):
        self.db = db

    async def verify_firebase_token(self, id_token: str) -> Dict[str, Any]:
        """Verify Firebase ID token and return user data"""
        try:
            decoded_token = firebase_auth.verify_id_token(id_token)
            return decoded_token
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid Firebase token: {str(e)}"
            )

    async def authenticate_user(self, id_token: str, device_info: Optional[Dict] = None) -> Dict[str, Any]:
        """Authenticate user with Firebase token and create session"""
        # Verify Firebase token
        firebase_data = await self.verify_firebase_token(id_token)
        firebase_uid = firebase_data['uid']

        # Find or create user
        user = self.db.query(User).filter(User.firebase_uid == firebase_uid).first()
        if not user:
            user = User(
                firebase_uid=firebase_uid,
                email=firebase_data.get('email'),
                phone=firebase_data.get('phone_number'),
                full_name=firebase_data.get('display_name'),
                profile_image_url=firebase_data.get('picture'),
                is_active=True
            )
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        elif not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated"
            )

        # Create JWT token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = self.create_access_token(
            data={"sub": str(user.id), "firebase_uid": firebase_uid},
            expires_delta=access_token_expires
        )

        # Create session in Redis
        session_data = {
            "user_id": str(user.id),
            "firebase_uid": firebase_uid,
            "email": user.email,
            "full_name": user.full_name,
            "device_info": device_info
        }
        await redis_service.set_session(access_token, session_data)

        # Create session record in database
        session = UserSession(
            user_id=user.id,
            session_token=access_token,
            device_info=device_info,
            expires_at=datetime.utcnow() + access_token_expires
        )
        self.db.add(session)
        self.db.commit()

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": str(user.id),
                "email": user.email,
                "phone": user.phone,
                "full_name": user.full_name,
                "profile_image_url": user.profile_image_url,
                "community_score": user.community_score,
                "innovation_contributions": user.innovation_contributions
            }
        }

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None):
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=15)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt

    async def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token and return user data"""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            user_id: str = payload.get("sub")
            if user_id is None:
                return None

            # Check session in Redis
            session_data = await redis_service.get_session(token)
            if not session_data:
                return None

            return session_data
        except JWTError:
            return None

    async def logout_user(self, token: str) -> bool:
        """Logout user by invalidating token"""
        try:
            # Remove from Redis
            await redis_service.invalidate_session(token)

            # Mark session as expired in database
            session = self.db.query(UserSession).filter(
                UserSession.session_token == token
            ).first()
            if session:
                session.expires_at = datetime.utcnow()
                self.db.commit()

            return True
        except Exception:
            return False

    async def get_current_user(self, token: str) -> Optional[User]:
        """Get current user from token"""
        session_data = await self.verify_token(token)
        if not session_data:
            return None

        user = self.db.query(User).filter(User.id == session_data["user_id"]).first()
        return user

    async def update_user_profile(self, user_id: uuid.UUID, profile_data: Dict[str, Any]) -> User:
        """Update user profile"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        for field, value in profile_data.items():
            if hasattr(user, field) and value is not None:
                setattr(user, field, value)

        user.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(user)
        return user