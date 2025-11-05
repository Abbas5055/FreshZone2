from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime

class CategoryResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    sort_order: int = 0
    is_active: bool = True

    class Config:
        from_attributes = True

class ProductResponse(BaseModel):
    id: str
    category_id: str
    name: str
    slug: str
    description: Optional[str] = None
    brand: Optional[str] = None
    weight: Optional[Decimal] = None
    regular_price: Decimal
    sale_price: Optional[Decimal] = None
    stock_quantity: int
    image_urls: List[str] = []
    video_url: Optional[str] = None
    is_active: bool = True
    is_featured: bool = False
    created_at: datetime

    class Config:
        from_attributes = True

class ProductListResponse(BaseModel):
    products: List[ProductResponse]
    total: int
    page: int
    per_page: int
    total_pages: int

class CartItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)

class CartItemResponse(BaseModel):
    product_id: str
    name: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    image_url: Optional[str] = None

class CartResponse(BaseModel):
    items: List[CartItemResponse]
    subtotal: Decimal
    tax_amount: Decimal
    delivery_fee: Decimal
    total_amount: Decimal