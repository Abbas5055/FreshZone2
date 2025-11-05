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

    # Admin relationships
    wallet = relationship("UserWallet", back_populates="user", uselist=False)
    bank_accounts = relationship("BankAccount", back_populates="user", uselist=False)
    upi_accounts = relationship("UPIAccount", back_populates="user", uselist=False)

    def get_wallet_balance(self):
        """Get current wallet balance"""
        return self.current_balance if self.wallet else 0.0

    def add_to_wallet(self, amount: float, description: str, reference_id=None, payment_method=None):
        """Add money to wallet"""
        if amount <= 0:
            return False

        # Create wallet if doesn't exist
        if not self.wallet:
            self.wallet = UserWallet(user_id=self.id, current_balance=0.0)

        old_balance = self.current_balance
        new_balance = old_balance + amount
        self.current_balance = new_balance

        # Create transaction
        transaction = WalletTransaction(
            user_id=self.id,
            transaction_type='top_up',
            amount=amount,
            balance_before=old_balance,
            balance_after=new_balance,
            reference_id=reference_id,
            reference_type='top_up',
            description=description,
            payment_method=payment_method or 'wallet',
            status='pending'
        )

        self.updated_at = datetime.now(timezone.utc)

        return True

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