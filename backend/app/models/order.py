from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, DECIMAL, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"), index=True)

    # Delivery Information
    delivery_address_id = Column(UUID(as_uuid=True), uuid.ForeignKey("user_addresses.id"))
    delivery_slot_start = Column(DateTime(timezone=True))
    delivery_slot_end = Column(DateTime(timezone=True))
    delivery_instructions = Column(Text)

    # Order Status
    status = Column(String(20), nullable=False, default='placed', index=True)  # placed, confirmed, packed, out_for_delivery, delivered, cancelled
    payment_status = Column(String(20), nullable=False, default='pending')  # pending, paid, failed, refunded

    # Financials
    subtotal = Column(DECIMAL(10, 2), nullable=False)
    delivery_fee = Column(DECIMAL(10, 2), nullable=False, default=0)
    tax_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    discount_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    tip_amount = Column(DECIMAL(10, 2), nullable=False, default=0)
    total_amount = Column(DECIMAL(10, 2), nullable=False)

    # Timestamps
    placed_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    confirmed_at = Column(DateTime(timezone=True))
    packed_at = Column(DateTime(timezone=True))
    out_for_delivery_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    cancelled_at = Column(DateTime(timezone=True))

    # Notes
    cancellation_reason = Column(Text)
    internal_notes = Column(Text)

    # Relationships
    user = relationship("User", back_populates="orders")
    delivery_address = relationship("UserAddress", back_populates="delivery_orders")
    order_items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="order")
    delivery_assignment = relationship("DeliveryAssignment", back_populates="order", uselist=False)

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), uuid.ForeignKey("orders.id", ondelete="CASCADE"))
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id"))
    quantity = Column(Integer, nullable=False)
    unit_price = Column(DECIMAL(10, 2), nullable=False)
    total_price = Column(DECIMAL(10, 2), nullable=False)
    product_snapshot = Column(JSONB)  # Product data snapshot at time of order
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    order = relationship("Order", back_populates="order_items")
    product = relationship("Product", back_populates="order_items")