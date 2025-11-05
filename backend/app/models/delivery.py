from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, DECIMAL, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class DeliveryPartner(Base):
    __tablename__ = "delivery_partners"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    partner_code = Column(String(50), unique=True, nullable=False)
    vehicle_type = Column(String(50))  # bike, car, bicycle
    vehicle_number = Column(String(20))
    is_available = Column(Boolean, default=True)
    current_latitude = Column(DECIMAL(10, 8))
    current_longitude = Column(DECIMAL(11, 8))
    last_location_update = Column(DateTime(timezone=True))
    rating = Column(DECIMAL(3, 2), default=0.0)
    total_deliveries = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User")
    assignments = relationship("DeliveryAssignment", back_populates="delivery_partner")

class DeliveryAssignment(Base):
    __tablename__ = "delivery_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), uuid.ForeignKey("orders.id"))
    delivery_partner_id = Column(UUID(as_uuid=True), uuid.ForeignKey("delivery_partners.id"))
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    picked_up_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    notes = Column(Text)

    # Relationships
    order = relationship("Order", back_populates="delivery_assignment")
    delivery_partner = relationship("DeliveryPartner", back_populates="assignments")