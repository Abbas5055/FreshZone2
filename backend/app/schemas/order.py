from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime

class AddressResponse(BaseModel):
    id: str
    type: str
    name: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    country: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_default: bool = False

    class Config:
        from_attributes = True

class CreateAddressRequest(BaseModel):
    type: str = Field(..., pattern="^(home|work|other)$")
    name: str
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_default: bool = False

class OrderItemResponse(BaseModel):
    id: str
    product_id: str
    name: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    image_url: Optional[str] = None

    class Config:
        from_attributes = True

class OrderResponse(BaseModel):
    id: str
    order_number: str
    status: str
    payment_status: str
    subtotal: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    tip_amount: Decimal
    total_amount: Decimal
    delivery_address: Optional[AddressResponse] = None
    items: List[OrderItemResponse]
    placed_at: datetime
    confirmed_at: Optional[datetime] = None
    packed_at: Optional[datetime] = None
    out_for_delivery_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    delivery_instructions: Optional[str] = None

    class Config:
        from_attributes = True

class OrderListResponse(BaseModel):
    orders: List[OrderResponse]
    total: int
    page: int
    per_page: int

class CreateOrderRequest(BaseModel):
    delivery_address_id: str
    delivery_slot_start: datetime
    delivery_slot_end: datetime
    delivery_instructions: Optional[str] = None
    tip_amount: Decimal = Field(default=0, ge=0)