from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime

# Product Management Schemas
class ProductPriceUpdate(BaseModel):
    regular_price: Decimal = Field(..., gt=0, description="New regular price")

class ProductStockUpdate(BaseModel):
    stock_quantity: int = Field(..., ge=0, description="New stock quantity")
    operation: str = Field(default="adjustment", pattern="^(stock_in|stock_out|adjustment|sale)$")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for stock change")

class BulkProductUpdate(BaseModel):
    product_id: str
    regular_price: Optional[Decimal] = Field(None, gt=0)
    stock_quantity: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None

class BulkUpdateRequest(BaseModel):
    updates: List[BulkProductUpdate] = Field(..., min_items=1, max_items=100)

# Discount Management Schemas
class DiscountCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    type: str = Field(..., pattern="^(percentage|fixed_amount|buy_x_get_y)$")
    value: Decimal = Field(..., gt=0)
    min_order_amount: Optional[Decimal] = Field(None, ge=0)
    max_discount_amount: Optional[Decimal] = Field(None, ge=0)
    applicable_to: str = Field(default="all", pattern="^(all|category|product|user)$")
    applicable_ids: Optional[List[str]] = None
    usage_limit: Optional[int] = Field(None, gt=0)
    user_limit: Optional[int] = Field(None, gt=0)
    is_active: bool = Field(default=True)
    is_public: bool = Field(default=True)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class DiscountUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    type: Optional[str] = Field(None, pattern="^(percentage|fixed_amount|buy_x_get_y)$")
    value: Optional[Decimal] = Field(None, gt=0)
    min_order_amount: Optional[Decimal] = Field(None, ge=0)
    max_discount_amount: Optional[Decimal] = Field(None, ge=0)
    applicable_to: Optional[str] = Field(None, pattern="^(all|category|product|user)$")
    applicable_ids: Optional[List[str]] = None
    usage_limit: Optional[int] = Field(None, gt=0)
    user_limit: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None
    is_public: Optional[bool] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class DiscountResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    type: str
    value: Decimal
    min_order_amount: Optional[Decimal]
    max_discount_amount: Optional[Decimal]
    applicable_to: str
    applicable_ids: Optional[List[str]]
    usage_limit: Optional[int]
    usage_count: int
    user_limit: Optional[int]
    is_active: bool
    is_public: bool
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

# Flash Sale Schemas
class FlashSaleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    product_id: Optional[str] = None
    category_id: Optional[str] = None
    original_price: Decimal = Field(..., gt=0)
    sale_price: Decimal = Field(..., gt=0)
    stock_limit: Optional[int] = Field(None, gt=0)
    start_time: datetime
    end_time: datetime

class FlashSaleResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    product_id: Optional[str]
    category_id: Optional[str]
    original_price: Decimal
    sale_price: Decimal
    discount_percentage: Decimal
    stock_limit: Optional[int]
    stock_sold: int
    start_time: datetime
    end_time: datetime
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

# Bulk Pricing Schemas
class BulkPricingCreate(BaseModel):
    product_id: str
    min_quantity: int = Field(..., gt=0)
    max_quantity: Optional[int] = Field(None, gt=0)
    discount_type: str = Field(..., pattern="^(percentage|fixed_amount)$")
    discount_value: Decimal = Field(..., gt=0)
    is_active: bool = Field(default=True)

class BulkPricingResponse(BaseModel):
    id: str
    product_id: str
    min_quantity: int
    max_quantity: Optional[int]
    discount_type: str
    discount_value: Decimal
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Inventory Management Schemas
class InventoryLogResponse(BaseModel):
    id: str
    product_id: str
    product_name: Optional[str]
    operation: str
    quantity: int
    previous_stock: Optional[int]
    new_stock: Optional[int]
    reason: Optional[str]
    reference_type: Optional[str]
    created_by: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class StockAlertResponse(BaseModel):
    id: str
    product_id: str
    product_name: Optional[str]
    alert_type: str
    threshold_value: Optional[int]
    current_stock: Optional[int]
    is_resolved: bool
    resolved_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

# Analytics Schemas
class InventoryReport(BaseModel):
    total_products: int
    low_stock_products: int
    out_of_stock_products: int
    total_inventory_value: float
    low_stock_items: List[Dict[str, Any]]
    recent_changes: List[Dict[str, Any]]

class SalesPerformance(BaseModel):
    total_revenue: float
    total_orders: int
    average_order_value: float
    top_selling_products: List[Dict[str, Any]]
    period: Dict[str, Optional[str]]

class AdminDashboardData(BaseModel):
    products: Dict[str, int]
    categories: int
    promotions: Dict[str, int]
    inventory: Dict[str, int]
    recent_activities: List[Dict[str, Any]]

# Admin Activity Schemas
class AdminActivityResponse(BaseModel):
    id: str
    admin_user_id: str
    admin_user_name: Optional[str]
    action: str
    entity_type: str
    entity_id: Optional[str]
    old_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

# Product List for Admin
class AdminProductResponse(BaseModel):
    id: str
    name: str
    slug: str
    sku: Optional[str]
    regular_price: Decimal
    sale_price: Optional[Decimal]
    stock_quantity: int
    reorder_level: int
    is_active: bool
    is_featured: bool
    category_name: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class AdminProductListResponse(BaseModel):
    products: List[AdminProductResponse]
    total: int
    page: int
    per_page: int
    total_pages: int

# Category Management
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    parent_id: Optional[str] = None
    image_url: Optional[str] = None
    sort_order: int = Field(default=0)
    is_active: bool = Field(default=True)

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    parent_id: Optional[str] = None
    image_url: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None

class AdminCategoryResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str]
    parent_id: Optional[str]
    image_url: Optional[str]
    sort_order: int
    is_active: bool
    created_at: datetime
    product_count: Optional[int] = 0

    class Config:
        from_attributes = True

# User Management
class AdminUserResponse(BaseModel):
    id: str
    email: Optional[str]
    phone: Optional[str]
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime]
    order_count: Optional[int] = 0

    class Config:
        from_attributes = True

# Response Wrappers
class AdminApiResponse(BaseModel):
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None