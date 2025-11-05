from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from uuid import UUID

from ...database import get_db
from ...services.wallet_service import WalletService
from ...services.auth_service import AuthService
from ...schemas.wallet import (
    TopUpRequest,
    TopUpResponse,
    WalletBalanceResponse,
    TransactionHistoryResponse,
    FeeCalculationResponse,
    TransactionResponse,
    CartTotalResponse,
    CheckoutResponse,
    AccountManagementResponse,
    AdminDashboardWalletResponse
)
from ...api.auth.router import get_current_user
from ...models import User, UserWallet, WalletTransaction, Order, Transaction
from ..shared.utils.logger import Logger

router = APIRouter(prefix="/api/wallet")

async def get_current_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> WalletBalanceResponse:
    """Get current user wallet balance"""
    wallet_service = WalletService(db)

    try:
        balance = wallet_service.get_wallet_balance(current_user.id)
        return WalletBalanceResponse(
            success: True,
            balance=balance,
            total_added=wallet_service.get_user_balance(current_user.id),
            total_spent=wallet_service.get_user_transaction_summary(current_user.id)['total_spent'],
            transaction_count=wallet_service.get_user_transaction_summary(current_user.id)['transaction_count'],
            monthly_spent=wallet_service.get_user_transaction_summary(current_user.id)['monthly_spent'],
            last_activity=wallet_service.get_user_transaction_summary(current_user.id)['last_activity'],
            current_balance=balance
        )
    except Exception as e:
        Logger.e(f"Error getting wallet balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get wallet balance"
        )

@router.post("/topup", response_model=TopUpResponse)
async def top_up_wallet(
    request: TopUpRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> TopUpResponse:
    """Add money to user wallet"""
    wallet_service = WalletService(db)

    try:
        result = await wallet_service.top_up_wallet(
            user_id=current_user.id,
            amount=float(request.amount),
            description=request.description,
            payment_method=request.payment_method,
            reference_id=None,
            ip_address=request.client.host
        )

        # Log the top-up activity
        if request.payment_method == 'razorpay':
            await wallet_service.log_transaction(
                user_id=current_user.id,
                transaction_type='top_up',
                amount=request.amount,
                description=request.description,
                payment_method=request.payment_method,
                gateway_transaction_id=request.gateway_transaction_id,
                ip_address=request.client.host,
                user_agent=request.headers.get("user-agent")
            )
        else:
            # For non-Razorpay payments, we'll create a manual transaction
            await wallet_service.log_transaction(
                user_id=current_user.id,
                transaction_type='top_up',
                amount=request.amount,
                description=request.description,
                payment_method=request.payment_method,
                ip_address=request.client.host,
                user_agent=request.headers.get("user-agent")
            )

        Logger.i(f"User {current_user.full_name} topped up ₹{request.amount} using {request.payment_method}")

        return TopUpResponse(
            success=True,
            balance=result['balance'],
            transaction_id=result['transaction_id'],
            message=f"Successfully added ₹{request.amount} to your wallet"
        )
    except Exception as e:
        Logger.e(f"Wallet top-up failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to top up wallet: {str(e)}"
        )

@router.get("/balance", response_model=WalletBalanceResponse)
async def get_balance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> WalletBalanceResponse:
    """Get current user wallet balance and transaction history"""
    wallet_service = WalletService(db)

    try:
        balance = wallet_service.get_wallet_balance(current_user.id)
        summary = wallet_service.get_user_transaction_summary(current_user.id)

        return WalletBalanceResponse(
            success: True,
            balance=balance,
            total_added=summary['total_added'],
            total_spent=summary['total_spent'],
            transaction_count=summary['transaction_count'],
            last_activity=summary['last_activity'],
            monthly_spent=summary['monthly_spent']
        )
    except Exception as e:
        Logger.e(f"Failed to get wallet balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get wallet balance: {str(e)}"
        )

@router.get("/transactions", response_model=TransactionHistoryResponse)
async def get_transaction_history(
    current_user: User = Depends(get_current_user),
    page: int = 1,
    per_page: int = 20,
    transaction_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> TransactionHistoryResponse:
    """Get user transaction history"""
    wallet_service = WalletService(db)

    try:
        result = wallet_service.get_transaction_history(
            user_id=current_user.id,
            page=page,
            per_page=per_page,
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit
        )

        return TransactionHistoryResponse(
            success=True,
            transactions=result['transactions'],
            pagination=result['pagination'],
            total=result['total'],
            page=result['page'],
            per_page=result['per_page'],
            total_pages=result['total_pages']
        )
    except Exception as e:
        Logger.e(f"Failed to get transaction history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get transaction history: {str(e)}"
        )

@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
async def get_transaction_details(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = db = Depends(get_db)
) -> TransactionResponse:
    """Get detailed transaction information"""
    wallet_service = WalletService(db)

    try:
        transaction = db.query(WalletTransaction).filter(
            WalletTransaction.id == UUID(transaction_id),
            WalletTransaction.user_id == current_user.id
        ).first()

        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found or doesn't belong to current user"
            )

        return TransactionResponse(
            success=True,
            id=str(transaction.id),
            transaction_type=transaction.transaction_type,
            amount=transaction.amount,
            balance_before=transaction.balance_before,
            balance_after=transaction.balance_after,
            description=transaction.description,
            payment_method=transaction.payment_method,
            status=transaction.status,
            created_at=transaction.created_at.isoformat(),
            updated_at=transaction.updated_at.isoformat() if transaction.updated_at else None
        )
    except Exception as e:
        Logger.e(f"Failed to get transaction details: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get transaction details: {str(e)}"
        )

@router.get("/admin/wallet/dashboard", response_model=AdminDashboardResponse)
async def get_admin_wallet_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> AdminDashboardResponse:
    """Get admin wallet dashboard data"""
    wallet_service = WalletService(db)

    try:
        if current_user.role not in ['admin', 'manager']:
            raise HTTPException(
                status=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )

        # Get admin's settlement account
        settlement_account = wallet_service.get_admin_settlement_account(current_user.id)

        # Get wallet summary
        summary = wallet_service.get_user_transaction_summary(current_user.id)

        # Get platform fee history
        fee_history = wallet_service.get_fee_history()

        # Get top spenders
        top_spenders = db.query(WalletTransaction).filter(
            WalletTransaction.user_id == current_user.id,
            WalletTransaction.transaction_type == 'order_payment'
        ).order_by(desc(WalletTransaction.amount.desc()).limit(10).all()

        # Get wallet analytics
        analytics = wallet_service.get_user_transaction_summary(current_user.id)

        return AdminDashboardResponse(
            success: True,
            wallet_balance=analytics['current_balance'],
            total_transactions=analytics['transaction_count'],
            total_revenue=analytics['total_revenue'],
            platform_fees_collected=fee_history.get('total_platform_fees', 0),
            monthly_revenue=analytics['monthly_revenue'],
            daily_transactions=analytics['daily_transactions'],
            top_spenders=[
                {
                    'user': t['user'],
                    'amount': float(t['amount'])
                } for t in top_spenders
            ],
            fee_structure_usage=fee_history.get('fee_structure_usage', []),
            recent_transactions=analytics['recent_transactions'][:5]
        )
    except Exception as e:
        Logger.e(f"Failed to get admin wallet dashboard: {e}")
        raise HTTPException(
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get admin wallet dashboard: {str(e)}"
        )

@router.get("/fees/calculate", response_model=FeeCalculationResponse)
async def calculate_cart_fees(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    cart_data: Dict[str, Any]
):
    """Calculate platform fees for a given cart"""
    wallet_service = WalletService(db)

    try:
        return wallet_service.calculate_cart_totals(
            cart_data['cart_items'],
            cart_data['delivery_fee'],
            cart_data['discount_amount'],
            current_user.id
        )
    except Exception as e:
        Logger.e(f"Fee calculation failed: {e}")
        raise HTTPException(
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate fees: {str(e)}"
        )

@router.post("/fees/collect", response_model=Dict[str, Any])
async def collect_platform_fee(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Collect platform fees from completed orders"""
    try:
        if current_user.role not in ['admin', 'manager']:
            raise HTTPException(
                status=status.HTTP_403_FORBIDDEN,
                detail="Admin access required for fee collection"
            )

        # Get completed orders with wallet payments
        completed_orders = db.query(Order).filter(
            Order.user_id == current_user.id,
            Order.payment_status == 'paid',
            Order.platform_fee_collected == 'pending',
            Order.total_amount > 0
        ).all()

        if not completed_orders:
            return {
                "success": True,
                "message": "No completed orders found for fee collection",
                "total_collected": 0
            }

        total_fees = sum(order.platform_fee_amount for order in completed_orders)
        total_orders = len(completed_orders)

        # Create a settlement for collected fees
        admin_user_id = current_user.id
        settlement_account_id = wallet_service.get_admin_settlement_account(admin_user_id)

        if not settlement_account_id:
            return {
                "success": False,
                "message": "No settlement account configured"
            }

        settlement_batch_id = wallet_service.create_settlement_batch(total_fees, admin_user_id, settlement_account_id)

        # Associate fees with settlement
        for order in completed_orders:
            wallet_service.add_platform_fee_to_settlement(order.id, order.platform_fee_amount, settlement_batch_id)

        # Mark fees as collected
        wallet_service.mark_fees_collected(completed_orders)

        return {
            "success": True,
            "orders_processed": total_orders,
            "total_fees": total_fees,
            "settlement_batch_id": settlement_batch_id,
            "total_collected": total_fees,
            "message": f"Successfully collected ₹{total_fees:.2f} in {total_orders} orders"
        }
    except Exception as e:
        Logger.e(f"Fee collection failed: {e}")
        raise HTTPException(
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to collect platform fees: {str(e)}"
        )

@router.get("/analytics/wallet-analytics", response_model=WalletAnalyticsResponse)
async def get_wallet_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> WalletAnalyticsResponse:
    """Get wallet analytics data"""
    wallet_service = WalletService(db)

    try:
        return wallet_service.get_user_transaction_summary(current_user.id)
    except Exception as e:
        Logger.e(f"Analytics failed: {e}")
        raise HTTPException(
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get wallet analytics: {str(e)}"
        )

@router.get("/account_management", response_model=AccountManagementResponse)
async def get_account_management(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> AccountManagementResponse:
    """Get user's linked accounts"""
    try:
        if current_user.role not in ['customer', 'admin', 'manager']:
            return AccountManagementResponse(
                success: True,
                message: "User role not supported for account management"
            )

        bank_accounts = self.db.query(BankAccount).filter(BankAccount.user_id == current_user.id).all()
        upi_accounts = self.db.query(UPIAccount).filter(UPIAccount.user_id == current_user.id).all()

        return AccountManagementResponse(
            success: True,
            bank_accounts=[{
                "id": acc.id,
                "account_type": acc.account_type,
                "account_holder_name": acc.account_holder_name,
                "account_number": acc.account_number,
                "bank_name": acc.bank_name,
                "ifsc_code": acc.ifsc_code,
                "is_default": acc.is_default,
                "verification_status": acc.verification_status
            } for acc in bank_accounts
            ] +
            [
                {
                    "id": acc.id,
                    "upi_id": acc.upi_id,
                    "upi_name": acc.upi_name,
                    "is_default": acc.is_default,
                    "is_verified": acc.is_verified
                }
                for acc in upi_accounts
            ]
        )
    except Exception as e:
        Logger.e(f"Account management failed: {e}")
        raise HTTPException(
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get account management data: {str(e)}"
        )