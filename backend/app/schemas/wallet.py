from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime

class TopUpRequest(BaseModel):
    amount: Decimal = Field(..., gt=0)
    description: str = Field(..., min_length=1, max_length=500)
    payment_method: str = Field(..., pattern="^(upi|card|wallet|razorpay|net_banking)$")
    gateway_transaction_id: Optional[str] = Field(None)

class TopUpResponse(BaseModel):
    success: bool
    balance: Decimal
    transaction_id: str
    message: str

class WalletBalanceResponse(BaseModel):
    success: bool
    balance: Decimal
    total_added: Decimal
    total_spent: Decimal
    transaction_count: int
    last_activity: Optional[str] = None
    monthly_spent: Optional[float] = None

class TransactionHistoryResponse(BaseModel):
    success: bool
    transactions: List[Dict[str, Any]]
    pagination: Dict[str, Any]
    total: int
    page: int
    per_page: int
    total_pages: int

class FeeCalculationResponse(BaseModel):
    cart_amount: Decimal
    fee_amount: Decimal
    fee_percentage: float
    final_amount: Decimal
    fee_structure: Dict[str, Any]
    final_amount_with_fee: Decimal

class TransactionResponse(BaseModel):
    id: str
    transaction_type: str
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    description: Optional[str]
    payment_method: str
    status: str
    created_at: str
    updated_at: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class TransactionHistoryItem(BaseModel):
    id: str
    transaction_type: str
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    description: Optional[str]
    payment_method: str
    status: str
    created_at: str
    updated_at: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class TopUpHistoryItem(BaseModel):
    id: str
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    description: str
    payment_method: str
    status: str
    created_at: str

    class Config:
        from_attributes = True

class TransactionHistoryItem:
    Config:
        from_attributes = True

class WalletTransaction(BaseModel):
    id: str
    user_id: str
    transaction_type: str
    amount: Decimal
    balance_before: Decimal
    balance_after: Decimal
    reference_id: Optional[str]
    reference_type: Optional[str]
    description: Optional[str]
    payment_method: Optional[str]
    gateway_transaction_id: Optional[str]
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True

# Admin Settlement Management
class SettlementAccountRequest(BaseModel):
    account_type: str = Field(..., pattern="^(bank|upi)$")
    account_holder_name: str = Field(..., min_length=2, max_length=255)
    account_number: str = Field(..., min_length=10, max_length=50)
    ifsc_code: str = Field(..., pattern="^[A-Z]{11}$")
    bank_name: str = Field(..., min_length=2, max_length=255)
    branch_name: Optional[str] = Field(None)
    account_type: str = Field(default='savings')
    is_default: bool = Field(default=False)
    is_active: bool = Field(default=True)

class SettlementAccountResponse(BaseModel):
    success: bool
    id: str
    account_type: str
    account_holder_name: str
    account_number: str
    bank_name: str
    ifsc_code: str
    upi_id: Optional[str] = None
    is_default: bool
    verification_status: str
    created_at: str
    updated_at: Optional[str] = None

class CreateUPIAccountRequest(BaseModel):
    upi_id: str = Field(..., min_length=10, max_length=255)
    upi_name: str = Field(..., min_length=2, max_length=255)
    is_default: bool = Field(default=False)
    is_verified: bool = Field(default=False)

class CreateUPIAccountResponse(BaseModel):
    success: bool
    upi_id: str
    is_verified: bool
    created_at: str

class BankAccountRequest(BaseModel):
    account_holder_name: str = Field(..., min_length=2, max_length=255)
    account_number: str = Field(..., min_length=10, max_length=50)
    ifsc_code: str = Field(..., pattern="^[A-Z]{11}$")
    bank_name: str = Field(..., min_length=2, max_length=255)
    branch_name: Optional[str] = None
    account_type: str = Field(default='savings')
    is_default: bool = Field(default=False)
    is_verified: bool = Field(default=False)
    verification_document_url: Optional[str] = None
    verification_status: str = Field(default='pending')

class BankAccountResponse(BaseModel):
    success: bool
    id: str
    user_id: str
    account_type: str
    account_holder_name: str
    account_number: str
    bank_name: str
    ifsc_code: str = Field(..., regex="^[A-Z]{11}$")
    branch_name: Optional[str] = None
    is_verified: bool
    verification_status: str
    created_at: str
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class AccountManagementResponse(BaseModel):
    success: bool
    message: str
    bank_accounts: List[BankAccountResponse] = []
    upi_accounts: List[CreateUPIAccountResponse] = []
    wallet_balance: Decimal = 0.00
    total_transactions: int = 0

# Cart and Checkout
class CartResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None

class CartItemResponse(BaseModel):
    id: str
    product_id: str
    name: str
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    image_url: Optional[str] = None

class CartTotalResponse(BaseModel):
    success: bool
    message: str
    subtotal: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    tip_amount: Decimal
    total_amount: Decimal
    item_count: int
    cart_items: List[CartItemResponse]

# Checkout Response
class CheckoutResponse(BaseModel):
    success: bool
    message: str
    order_id: str
    order_number: str
    total_amount: Decimal
    platform_fee: Decimal
    vendor_payout: Decimal
    admin_payout: Decimal
    final_amount: Decimal
    cart_items: List[CartItemResponse]
    created_at: str
    estimated_delivery_time: str

# Platform Fee History
class PlatformFeeHistoryResponse(BaseModel):
    success: bool
    fees: List[Dict[str, Any]]
    total_platform_fees: Decimal
    total_orders: int
    collected_amount: Decimal
    pending_amount: Decimal
    settlement_count: int
    period: Dict[str, str]

class SettlementHistoryResponse(BaseModel):
    success: bool
    settlements: List[Dict[str, Any]]
    total_amount: Decimal
    platform_fees_collected: Decimal
    vendor_payouts: Decimal
    admin_payouts: Decimal
    admin_payouts: Decimal
    settlement_count: int
    period: Dict[str, str]

# Analytics Response
class WalletAnalyticsResponse(BaseModel):
    success: bool
    total_users: int
    total_wallet_balance: Decimal
    total_transactions: int
    total_revenue: Decimal
    platform_fees_collected: Decimal
    monthly_revenue: Decimal
    active_users: int
    daily_transactions: int
    top_spenders: List[Dict[str, Any]]
    revenue_sources: List[Dict[str, Any]]
    fee_structure_usage: List[Dict[str, Any]]

# Admin Dashboard Widget Data
class AdminDashboardWalletResponse(BaseModel):
    success: bool
    total_wallet_balance: Decimal
    total_transactions: int
    daily_revenue: Decimal
    monthly_revenue: Decimal
    pending_settlements: int
    active_settlements: int
    recent_transactions: List[Dict[str, Any]]
    low_wallet_alerts: List[Dict[str, Any]]
    fee_structure_usage: List[Dict[str, Any]]