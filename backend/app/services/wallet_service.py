from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc
from fastapi import HTTPException, status
from datetime import datetime, timezone
import uuid

from ..database import get_db, redis_service
from ..models import (
    User, UserWallet, WalletTransaction, PlatformFeeStructure, Order,
    UserWallet, UserWalletTransaction, PlatformFeeStructure, Order
)
from ..config import settings
from ..schemas.wallet import (
    WalletBalanceResponse,
    TransactionHistoryResponse,
    TopUpRequest,
    TopUpResponse,
    FeeCalculationResponse
)
from ..utils.logger import Logger

class WalletService:
    """Service for handling all wallet operations"""

    def __init__(self, db: Session):
        self.db = db

    def get_user_wallet(self, user_id: uuid.UUID) -> Optional[UserWallet]:
        """Get user wallet or create if doesn't exist"""
        wallet = self.db.query(UserWallet).filter(UserWallet.user_id == user_id).first()
        return wallet

    def create_wallet(self, user_id: uuid.UUID) -> UserWallet:
        """Create wallet for user if it doesn't exist"""
        existing_wallet = self.get_user_wallet(user_id)
        if existing_wallet:
            return existing_wallet

        wallet = UserWallet(
            user_id=user_id,
            current_balance=0.0,
            total_added=0.0,
            total_spent=0.0,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        self.db.add(wallet)
        self.db.commit()
        self.db.refresh(wallet)
        return wallet

    def get_wallet_balance(self, user_id: uuid.UUID) -> float:
        """Get current wallet balance"""
        wallet = self.get_user_wallet(user_id)
        return wallet.current_balance if wallet else 0.0

    async def top_up_wallet(
        self,
        user_id: uuid.UUID,
        amount: float,
        description: str,
        reference_id: Optional[uuid.UUID] = None,
        payment_method: str = 'wallet'
    ) -> Dict[str, Any]:
        """Add money to user wallet"""
        wallet = self.get_user_wallet(user_id)
        if not wallet:
            wallet = self.create_wallet(user_id)

        old_balance = wallet.current_balance
        new_balance = old_balance + amount

        # Create transaction record
        transaction = WalletTransaction(
            user_id=user_id,
            transaction_type='top_up',
            amount=amount,
            balance_before=old_balance,
            balance_after=new_balance,
            reference_id=reference_id,
            reference_type='top_up',
            description=description,
            payment_method=payment_method,
            status='success',
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        # Update wallet balance
        wallet.current_balance = new_balance
        wallet.total_added += amount
        wallet.updated_at = datetime.now(timezone.utc)

        # Add transaction
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(wallet)

        # Clear wallet cache
        await redis_service.delete(f"wallet:{user_id}")

        return {
            "success": True,
            "balance": new_balance,
            "transaction_id": str(transaction.id)
        }

    def get_transaction_history(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        per_page: int = 20,
        transaction_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """Get user transaction history"""
        query = self.db.query(WalletTransaction).filter(
            WalletTransaction.user_id == user_id
        ).order_by(desc(WalletTransaction.created_at))

        # Apply filters
        if transaction_type:
            query = query.filter(WalletTransaction.transaction_type == transaction_type)

        if start_date:
            query = query.filter(WalletTransaction.created_at >= start_date)
        if end_date:
            query = query.filter(WalletTransaction.created_at <= end_date)

        if limit:
            query = query.limit(limit)

        total = query.count()
        total_pages = (total + per_page - 1) // Fix division
        offset = (page - 1) * per_page

        transactions = query.offset(offset).all()
        transactions_data = [
            {
                "id": str(transaction.id),
                "transaction_type": transaction.transaction_type,
                "amount": float(transaction.amount),
                "balance_before": float(transaction.balance_before),
                "balance_after": float(transaction.balance_after),
                "description": transaction.description,
                "payment_method": transaction.payment_method,
                "status": transaction.status,
                "created_at": transaction.created_at.isoformat(),
                "updated_at": transaction.updated_at.isoformat() if transaction.updated_at else None
            }
            for transaction in transactions
        ]

        return {
            "success": True,
            "transactions": transactions_data,
            "pagination": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages
            }
        }

    def calculate_platform_fee(self, cart_amount: float) -> Dict[str, Any]:
        """Calculate platform fee based on cart amount"""
        # Find the appropriate fee structure
        fee_structure = self.db.query(PlatformFeeStructure).filter(
            PlatformFeeStructure.is_active == True
        ).order_by(PlatformFeeStructure.max_amount.desc()).first()

        if not fee_structure:
            # Default to 20% if no fee structure is found
            return {
                "fee_amount": cart_amount * 0.20,
                "fee_percentage": 20.0,
                "final_amount": cart_amount * 1.20
            }

        # Calculate fee based on cart amount
        if cart_amount < fee_structure.min_amount:
            fee_amount = cart_amount * (fee_structure.fee_percentage / 100)
        elif cart_amount <= fee_structure.max_amount:
            fee_amount = cart_amount * (fee_structure.fee_percentage / 100)
        else:
            fee_amount = fee_structure.fixed_fee

        final_amount = cart_amount + fee_amount

        return {
            "cart_amount": cart_amount,
            "fee_amount": fee_amount,
            "fee_percentage": (fee_amount / cart_amount) * 100,
            "final_amount": final_amount,
            "fee_structure": {
                "min_amount": float(fee_structure.min_amount),
                "max_amount": float(fee_structure.max_amount),
                "fee_percentage": float(fee_structure.fee_percentage),
                "fixed_fee": float(fee_structure.fixed_fee)
            }
        }

    def create_settlement_batch(
        self,
        total_amount: float,
        admin_user_id: uuid.UUID,
        settlement_account_id: uuid.UUID
    ) -> str:
        """Create a settlement batch for platform fees"""
        settlement_batch_id = f"SETTLEMENTMENT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_BATCH_{uuid.uuid4().hex[:8].upper()}"

        settlement = Settlement(
            settlement_batch_id=settlement_batch_id,
            total_amount=total_amount,
            platform_fee_amount=0, 0,  # Will be calculated separately
            vendor_payout_amount=0, 0, # Will be calculated separately
            admin_payout_amount=0, 0, # Will be calculated separately
            status='pending',
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        self.db.add(settlement)
        self.db.commit()

        return settlement_batch_id

    def add_platform_fee_to_settlement(
        self,
        order_id: uuid.UUID,
        fee_amount: float
    ) -> bool:
        """Add platform fee to existing settlement batch"""
        # Find active fee structure
        fee_structure = self.db.query(PlatformFeeStructure).filter(
            PlatformFeeStructure.is_active == True
        ).order_by(PlatformFeeStructure.max_amount.desc()).first()

        if not fee_structure:
            return False

        # Calculate fee amount
        order = self.db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return False

        fee_amount = order.total_amount * (fee_structure.fee_percentage / 100)

        # Create platform fee record
        platform_fee = PlatformFee(
            order_id=order_id,
            order_amount=order.total_amount,
            fee_amount=fee_amount,
            fee_percentage=(fee_amount / order.total_amount) * 100,
            fee_structure_id=fee_structure.id,
            status='collected',
            collected_at=datetime.now(timezone.utc),
            created_at=datetime.now(timezone.utc())
        )

        self.db.add(platform_fee)
        self.db.commit()

        return True

    def get_admin_settlement_account(self, admin_user_id: uuid.UUID) -> Optional[Dict[str, Any]]:
        """Get admin's settlement account"""
        from ..models import SettlementAccount

        account = self.db.query(SettlementAccount).filter(
            SettlementAccount.admin_user_id == admin_user_id,
            SettlementAccount.is_active == True,
            SettlementAccount.is_default == True
        ).first()

        if account:
            return {
                "id": str(account.id),
                "account_type": account.account_type,
                "account_holder_name": account.account_holder_name,
                "account_number": account.account_number,
                "bank_name": account.bank_name,
                "upi_id": account.upi_id if hasattr(account, 'upi_id') else None,
                "is_default": account.is_default,
                "verification_status": account.verification_status
            }
        return None

    def process_settlements(self, admin_user_id: uuid.UUID) -> Dict[str, Any]:
        """Process pending platform fees and create settlements"""
        # Get pending platform fees
        pending_fees = self.db.query(PlatformFee).filter(
            PlatformFee.status == 'pending'
        ).order_by(PlatformFee.created_at).all()

        if not pending_fees:
            return {"success": True, "message": "No pending fees to settle"}

        # Group fees by fee structure
        fee_groups = {}
        for fee in pending_fees:
            if fee.fee_structure_id not in fee_groups:
                fee_groups[fee.fee_structure_id] = []
            fee_groups[fee.fee_structure_id].append(fee)

        # Create settlement batch for each fee structure group
        settlement_batches = []
        for fee_structure_id, fees in fee_groups.items():
            total_fee_amount = sum(fee.fee_amount for fee in fees)

            if total_fee_amount > 0:
                settlement_batch_id = self.create_settlement_batch(
                    total_amount=total_fee_amount,
                    admin_user_id=admin_user_id,
                    settlement_account_id=await self.get_admin_settlement_account(admin_user_id)
                )

                # Associate fees with settlement batch
                for fee in fees:
                    fee.settlement_id = settlement_batch_id
                    self.db.add(fee)

                settlement_batches.append(settlement_batch_id)
                self.db.commit()

        return {
            "success": True,
            "settlements": settlement_batches,
            "total_settled_amount": sum(
                batch.total_fee_amount for batch in settlement_batches
            )
        }

    def get_platform_fee_structure(self) -> List[Dict[str, Any]]:
        """Get all active platform fee structures"""
        return self.db.query(PlatformFeeStructure).filter(
            PlatformFee.is_active == True
        ).order_by(PlatformFee.min_amount).all())

    def calculate_cart_totals(
        self,
        cart_items: List[Dict[str, Any]],
        delivery_fee: float = 30.0,  # Default delivery fee
        discount_amount: float = 0.0,  # Will be calculated based on discounts
        user_id: uuid.UUID
    ) -> Dict[str, Any]:
        """Calculate cart totals including platform fees"""
        # Calculate subtotal
        subtotal = sum(item['quantity'] * item['unit_price'] for item in cart_items)

        # Get platform fee
        fee_data = self.calculate_platform_fee(subtotal + delivery_fee + discount_amount)

        final_amount = subtotal + delivery_fee + fee_data['fee_amount'] + discount_amount

        return {
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "discount_amount": discount_amount,
            "fee_amount": fee_data['fee_amount'],
            "fee_percentage": fee_data['fee_percentage'],
            "final_amount": final_amount,
            "cart_items": cart_items,
            "total_amount": final_amount
        }

    def get_user_wallet_balance(self, user_id: uuid.UUID) -> float:
        """Get current wallet balance for user"""
        wallet = self.get_user_wallet(user_id)
        return wallet.current_balance if wallet else 0.0

    def get_user_transaction_summary(
        self,
        user_id: uuid.UUID
    ) -> Dict[str, Any]:
        """Get summary of user's wallet activity"""
        wallet = self.get_user_wallet(user_id)
        if not wallet:
            return {
                "total_added": 0.0,
                "total_spent": 0.0,
                "transaction_count": 0,
                "last_activity": None
            }

        transactions = self.get_transaction_history(user_id)

        recent_transactions = transactions[:5]  # Last 5 transactions
        total_spent = sum(
            t['amount'] for t in recent_transactions
            if t['transaction_type'] == 'order_payment'
        )

        return {
            "total_added": wallet.total_added,
            "total_spent": total_spent,
            "transaction_count": len(transactions),
            "recent_activity": recent_transactions[0]['created_at'] if recent_transactions else None,
            "current_balance": wallet.current_balance,
            "monthly_spent": total_spent / 30,  # Approximate monthly spending
            "last_activity": recent_transactions[0]['created_at'] if recent_transactions else None
        }