from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    firebase_uid = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, index=True)
    phone = Column(String(20), unique=True, index=True)
    full_name = Column(String(100))
    profile_image_url = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Zone module specific fields
    bio = Column(Text)
    community_score = Column(Integer, default=0)
    innovation_contributions = Column(Integer, default=0)

    # Admin fields
    role = Column(String(20), default='customer')  # 'customer', 'admin', 'manager'
    permissions = Column(JSONB)  # Admin permissions
    last_login = Column(DateTime(timezone=True))

    # Relationships
    addresses = relationship("UserAddress", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user")
    feedback_submissions = relationship("FeedbackSubmission", back_populates="user")
    feature_votes = relationship("FeatureVote", back_populates="user")
    beta_tester_entries = relationship("BetaTester", back_populates="user")
    donations = relationship("Donation", back_populates="user")

class UserAddress(Base):
    __tablename__ = "user_addresses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    type = Column(String(20), nullable=False)  # 'home', 'work', 'other'
    name = Column(String(100), nullable=False)
    address_line1 = Column(Text, nullable=False)
    address_line2 = Column(Text)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    postal_code = Column(String(20), nullable=False)
    country = Column(String(100), default='India')
    latitude = Column(String(10, 8))
    longitude = Column(String(11, 8))
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="addresses")
    delivery_orders = relationship("Order", back_populates="delivery_address")