from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, Date, DECIMAL, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class CharitableCampaign(Base):
    __tablename__ = "charitable_campaigns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    organization_name = Column(String(255), nullable=False)
    category = Column(String(100))  # 'community_workers', 'animal_shelter', 'homeless_aid', 'education'
    target_amount = Column(DECIMAL(10, 2))
    raised_amount = Column(DECIMAL(10, 2), default=0)
    start_date = Column(Date)
    end_date = Column(Date)
    is_active = Column(Boolean, default=True)
    images = Column(ARRAY(Text))
    thank_you_message = Column(Text)
    impact_report = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    donations = relationship("Donation", back_populates="campaign")

class Donation(Base):
    __tablename__ = "donations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(UUID(as_uuid=True), uuid.ForeignKey("charitable_campaigns.id"))
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    amount = Column(DECIMAL(10, 2), nullable=False)
    transaction_id = Column(UUID(as_uuid=True), uuid.ForeignKey("transactions.id"))
    is_anonymous = Column(Boolean, default=False)
    message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    campaign = relationship("CharitableCampaign", back_populates="donations")
    user = relationship("User", back_populates="donations")
    transaction = relationship("Transaction", back_populates="donations")