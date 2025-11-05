from sqlalchemy import Column, String, Text, DECIMAL, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), uuid.ForeignKey("orders.id"), index=True)
    transaction_id = Column(String(100), unique=True, nullable=False)  # Razorpay transaction ID
    payment_method = Column(String(50), nullable=False)  # upi, card, wallet, net_banking
    payment_provider = Column(String(50), nullable=False, default='razorpay')
    amount = Column(DECIMAL(10, 2), nullable=False)
    currency = Column(String(3), default='INR')
    status = Column(String(20), nullable=False, default='pending', index=True)  # pending, success, failed, refunded
    gateway_response = Column(JSONB)  # Raw response from payment gateway
    refund_amount = Column(DECIMAL(10, 2), default=0)
    refund_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    order = relationship("Order", back_populates="transactions")
    donations = relationship("Donation", back_populates="transaction")