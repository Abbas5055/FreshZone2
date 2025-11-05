from sqlalchemy import Column, String, Boolean, DateTime, Text, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB, INET
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class Discount(Base):
    __tablename__ = "discounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    type = Column(String(50), nullable=False)  # 'percentage', 'fixed_amount', 'buy_x_get_y'
    value = Column(Integer, nullable=False)  # Discount value (percentage or amount)
    min_order_amount = Column(Integer)  # Minimum order amount to apply discount
    max_discount_amount = Column(Integer)  # Maximum discount amount (for percentage discounts)
    applicable_to = Column(String(50), default='all')  # 'all', 'category', 'product', 'user'
    applicable_ids = Column(JSONB)  # Array of category/product/user IDs
    usage_limit = Column(Integer)  # Total usage limit
    usage_count = Column(Integer, default=0)  # Current usage count
    user_limit = Column(Integer)  # Usage limit per user
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=True)  # Show to customers
    start_date = Column(DateTime(timezone=True))
    end_date = Column(DateTime(timezone=True))
    created_by = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    product_discounts = relationship("ProductDiscount", back_populates="discount", cascade="all, delete-orphan")

class FlashSale(Base):
    __tablename__ = "flash_sales"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id"))
    category_id = Column(UUID(as_uuid=True), uuid.ForeignKey("categories.id"))
    original_price = Column(Integer, nullable=False)
    sale_price = Column(Integer, nullable=False)
    stock_limit = Column(Integer)
    stock_sold = Column(Integer, default=0)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True)
    created_by = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    product = relationship("Product")
    category = relationship("Category")
    creator = relationship("User", foreign_keys=[created_by])

class ProductDiscount(Base):
    __tablename__ = "product_discounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id", ondelete="CASCADE"))
    discount_id = Column(UUID(as_uuid=True), uuid.ForeignKey("discounts.id", ondelete="CASCADE"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    product = relationship("Product")
    discount = relationship("Discount", back_populates="product_discounts")

class BulkPricing(Base):
    __tablename__ = "bulk_pricing"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id", ondelete="CASCADE"))
    min_quantity = Column(Integer, nullable=False)
    max_quantity = Column(Integer)
    discount_type = Column(String(20), nullable=False)  # 'percentage', 'fixed_amount'
    discount_value = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    product = relationship("Product")

class InventoryLog(Base):
    __tablename__ = "inventory_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id"))
    operation = Column(String(20), nullable=False)  # 'stock_in', 'stock_out', 'adjustment', 'sale'
    quantity = Column(Integer, nullable=False)  # Positive for stock in, negative for stock out
    previous_stock = Column(Integer)
    new_stock = Column(Integer)
    reason = Column(Text)
    reference_type = Column(String(50))  # 'order', 'adjustment', 'return', 'purchase'
    reference_id = Column(UUID(as_uuid=True))
    created_by = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    product = relationship("Product")
    creator = relationship("User", foreign_keys=[created_by])

class StockAlert(Base):
    __tablename__ = "stock_alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id"))
    alert_type = Column(String(20), nullable=False)  # 'low_stock', 'out_of_stock', 'overstock'
    threshold_value = Column(Integer)  # Reorder level or other threshold
    current_stock = Column(Integer)
    is_resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime(timezone=True))
    resolved_by = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    product = relationship("Product")
    resolver = relationship("User", foreign_keys=[resolved_by])

class AdminActivityLog(Base):
    __tablename__ = "admin_activity_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_user_id = Column(UUID(as_uuid=True), uuid.ForeignKey("users.id"))
    action = Column(String(50), nullable=False)  # 'create_product', 'update_price', 'update_stock', 'create_discount'
    entity_type = Column(String(50), nullable=False)  # 'product', 'category', 'discount', 'order'
    entity_id = Column(UUID(as_uuid=True))
    old_values = Column(JSONB)
    new_values = Column(JSONB)
    ip_address = Column(INET)
    user_agent = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    admin_user = relationship("User", foreign_keys=[admin_user_id])