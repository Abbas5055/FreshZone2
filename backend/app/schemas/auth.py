from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from datetime import datetime

class FirebaseLoginRequest(BaseModel):
    id_token: str

class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: Dict[str, Any]

class UserProfileResponse(BaseModel):
    id: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    full_name: Optional[str] = None
    profile_image_url: Optional[str] = None
    bio: Optional[str] = None
    community_score: int = 0
    innovation_contributions: int = 0
    is_active: bool = True
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    profile_image_url: Optional[str] = None
    bio: Optional[str] = None

class MessageResponse(BaseModel):
    message: str