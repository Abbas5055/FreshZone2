from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer, ForeignKey, DECIMAL, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class UserWallet(Base):
    __tablename__ = "user_wallets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    current_balance = Column(DECIMAL(10, 2), default=0.00)
    total_added = Column(DECIMAL(10, 2), default=0.00)
    total_spent = Column(DECIMAL(10, 2), default=0.00)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="wallet")
    transactions = relationship("WalletTransaction", back_populates="user_wallet", cascade="all, delete-orphan")

class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    transaction_type = Column(String(20), nullable=False)  # 'top_up', 'order_payment', 'refund', 'withdrawal'
    amount = Column(DECIMAL(10, 2), nullable=False)
    balance_before = Column(DECIMAL(10, 2), nullable=False)
    balance_after = Column(DECIMAL(10, 2), nullable=False)
    reference_id = Column(UUID(as_uuid=True))  # Can reference order_id, transaction_id, etc.
    reference_type = Column(String(50))  # 'order', 'refund', 'withdrawal', 'top_up'
    description = Column(Text)
    payment_method = Column(String(50))  # 'upi', 'card', 'wallet', 'razorpay'
    gateway_transaction_id = Column(String(100))  # External transaction ID
    status = Column(String(20), nullable=False, default='pending')  # 'pending', 'success', 'failed', 'refunded'
    extra_metadata = Column(JSONB)  # Additional transaction metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User")
    user_wallet = relationship("UserWallet", back_populates="transactions")

class PlatformFeeStructure(Base):
    __tablename__ = "platform_fee_structure"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    min_amount = Column(DECIMAL(10, 2), nullable=False)
    max_amount = Column(DECIMAL(10, 2))
    fee_percentage = Column(DECIMAL(5, 2), nullable=False)  # Percentage fee
    fixed_fee = Column(DECIMAL(10, 2), default=0.00)  # Fixed fee amount
    fee_type = Column(String(20), nullable=False, default='percentage')  # 'percentage', 'fixed', 'hybrid'
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    fees = relationship("PlatformFee", back_populates="fee_structure")

class PlatformFee(Base):
    __tablename__ = "platform_fees"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"))
    order_amount = Column(DECIMAL(10, 2), nullable=False)
    fee_amount = Column(DECIMAL(10, 2), nullable=False)
    fee_percentage = Column(DECIMAL(5, 2))
    fee_structure_id = Column(UUID(as_uuid=True), ForeignKey("platform_fee_structure.id"))
    status = Column(String(20), nullable=False, default='pending')  # 'pending', 'collected', 'refunded'
    collected_at = Column(DateTime(timezone=True))
    settled_at = Column(DateTime(timezone=True))
    settled_to_account_id = Column(UUID(as_uuid=True), ForeignKey("settlement_accounts.id"))
    transaction_id = Column(UUID(as_uuid=True), ForeignKey("transactions.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    order = relationship("Order")
    fee_structure = relationship("PlatformFeeStructure")
    transaction = relationship("Transaction")
    settlement_account = relationship("SettlementAccount")
    settlement_transactions = relationship("SettlementTransaction", back_populates="platform_fee")

class BankAccount(Base):
    __tablename__ = "bank_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    account_holder_name = Column(String(255), nullable=False)
    account_number = Column(String(50), nullable=False)
    ifsc_code = Column(String(11), nullable=False)  # Indian Financial System Code
    bank_name = Column(String(255), nullable=False)
    branch_name = Column(String(255))
    account_type = Column(String(50), default='savings')  # 'savings', 'current', 'salary'
    is_default = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    verification_status = Column(String(20), default='pending')  # 'pending', 'verified', 'failed'
    verification_document_url = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="bank_accounts")

class UpiAccount(Base):
    __tablename__ = "upi_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    upi_id = Column(String(255), nullable=False)  # Virtual Payment Address
    upi_name = Column(String(255), nullable=False)
    is_default = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="upi_accounts")

class SettlementAccount(Base):
    __tablename__ = "settlement_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    account_type = Column(String(20), nullable=False)  # 'bank', 'upi'
    account_holder_name = Column(String(255), nullable=False)
    account_number = Column(String(50))  # Bank account number or UPI ID
    ifsc_code = Column(String(11))  # For bank accounts
    bank_name = Column(String(255))  # For bank accounts
    upi_id = Column(String(255))  # For UPI accounts
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)
    verification_status = Column(String(20), default='pending')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    __table_args__ = (
        UniqueConstraint('admin_user_id', 'account_number', 'ifsc_code', name='uq_settlement_account_uniqueness'),
    )

    # Relationships
    admin_user = relationship("User")
    platform_fees = relationship("PlatformFee", back_populates="settlement_account")
    settlement_transactions = relationship("SettlementTransaction", back_populates="settlement_account")

class Settlement(Base):
    __tablename__ = "settlements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settlement_batch_id = Column(String(100), unique=True, nullable=False)
    total_amount = Column(DECIMAL(10, 2), nullable=False)
    platform_fee_amount = Column(DECIMAL(10, 2), nullable=False)
    vendor_payout_amount = Column(DECIMAL(10, 2), nullable=False)
    admin_payout_amount = Column(DECIMAL(10, 2), nullable=False)
    status = Column(String(20), default='pending')  # 'pending', 'processing', 'completed', 'failed'
    settlement_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    platform_fees = relationship("PlatformFee", back_populates="settlement")
    settlement_transactions = relationship("SettlementTransaction", back_populates="settlement")

class SettlementTransaction(Base):
    __tablename__ = "settlement_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    settlement_id = Column(UUID(as_uuid=True), ForeignKey("settlements.id", ondelete="CASCADE"))
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"))
    platform_fee_amount = Column(DECIMAL(10, 2), nullable=False)
    vendor_payout_amount = Column(DECIMAL(10, 2), nullable=False)
    admin_payout_amount = Column(DECIMAL(10, 2), nullable=False)
    settlement_account_id = Column(UUID(as_uuid=True), ForeignKey("settlement_accounts.id"))
    status = Column(String(20), nullable=False, default='pending')
    utr_number = Column(String(50))  # UTR for UPI settlements
    transaction_reference = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    settlement = relationship("Settlement", back_populates="settlement_transactions")
    order = relationship("Order")
    settlement_account = relationship("SettlementAccount")