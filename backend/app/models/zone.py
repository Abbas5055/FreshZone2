from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class Feature(Base):
    __tablename__ = "features"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100))  # 'fresh', 'zone', 'infrastructure'
    status = Column(String(20), default='planned', index=True)  # planned, in_progress, beta, launched
    priority = Column(Integer, default=0)
    expected_completion = Column(Date)
    mockup_urls = Column(ARRAY(Text))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    votes = relationship("FeatureVote", back_populates="feature", cascade="all, delete-orphan")
    beta_features = relationship("BetaFeature", back_populates="feature")

class FeatureVote(Base):
    __tablename__ = "feature_votes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id = Column(UUID(as_uuid=True), uuid.ForeignKey("features.id", ondelete="CASCADE"))
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id", ondelete="CASCADE"))
    vote_type = Column(String(10), nullable=False)  # 'up', 'down'
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    feature = relationship("Feature", back_populates="votes")
    user = relationship("User", back_populates="feature_votes")

class FeedbackSubmission(Base):
    __tablename__ = "feedback_submissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"), index=True)
    type = Column(String(50), nullable=False)  # 'bug_report', 'feature_request', 'general_feedback'
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100))
    status = Column(String(20), default='new', index=True)  # new, reviewed, in_progress, resolved, closed
    admin_response = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="feedback_submissions")

class BetaFeature(Base):
    __tablename__ = "beta_features"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    feature_id = Column(UUID(as_uuid=True), uuid.ForeignKey("features.id"))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    max_testers = Column(Integer)
    current_testers = Column(Integer, default=0)
    start_date = Column(DateTime(timezone=True))
    end_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    feature = relationship("Feature", back_populates="beta_features")
    testers = relationship("BetaTester", back_populates="beta_feature", cascade="all, delete-orphan")

class BetaTester(Base):
    __tablename__ = "beta_testers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    beta_feature_id = Column(UUID(as_uuid=True), uuid.ForeignKey("beta_features.id", ondelete="CASCADE"))
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id", ondelete="CASCADE"))
    joined_at = Column(DateTime(timezone=True), server_default=func.now())
    feedback_submitted = Column(Integer, default=0)

    # Relationships
    beta_feature = relationship("BetaFeature", back_populates="testers")
    user = relationship("User", back_populates="beta_tester_entries")