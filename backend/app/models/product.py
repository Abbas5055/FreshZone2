from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, DECIMAL, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base
import uuid

class Category(Base):
    __tablename__ = "categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text)
    parent_id = Column(UUID(as_uuid=True), uuid.ForeignKey("categories.id"))
    image_url = Column(Text)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    products = relationship("Product", back_populates="category")
    children = relationship("Category", backref=relationship("parent", remote_side=[id]))

class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id = Column(UUID(as_uuid=True), uuid.ForeignKey("categories.id"), index=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, nullable=False)
    description = Column(Text)
    brand = Column(String(100), index=True)
    sku = Column(String(100), unique=True)
    barcode = Column(String(50))
    weight = Column(DECIMAL(8, 2))  # in grams

    # Pricing
    regular_price = Column(DECIMAL(10, 2), nullable=False)
    sale_price = Column(DECIMAL(10, 2))
    cost_price = Column(DECIMAL(10, 2))

    # Inventory
    stock_quantity = Column(Integer, default=0)
    reorder_level = Column(Integer, default=10)
    is_track_inventory = Column(Boolean, default=True)

    # Media
    image_urls = Column(ARRAY(Text))
    video_url = Column(Text)

    # Status
    is_active = Column(Boolean, default=True, index=True)
    is_featured = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    category = relationship("Category", back_populates="products")
    attributes = relationship("ProductAttribute", back_populates="product", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="product")

    # Search vector
    __table_args__ = (
        {'schema': None}
    )

class ProductAttribute(Base):
    __tablename__ = "product_attributes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), uuid.ForeignKey("products.id", ondelete="CASCADE"))
    attribute_name = Column(String(100), nullable=False)
    attribute_value = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    product = relationship("Product", back_populates="attributes")