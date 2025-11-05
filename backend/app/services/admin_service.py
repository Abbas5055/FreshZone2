from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc, asc
from fastapi import HTTPException, status
import uuid
from datetime import datetime, timezone

from ..models import (
    User, Product, Category, Discount, FlashSale, ProductDiscount,
    BulkPricing, InventoryLog, StockAlert, AdminActivityLog
)
from ..database import redis_service

class AdminService:
    """Service for handling all admin operations"""

    def __init__(self, db: Session):
        self.db = db

    def check_admin_permissions(self, user_id: uuid.UUID, required_permission: str) -> bool:
        """Check if user has admin permissions"""
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user or user.role not in ['admin', 'manager']:
            return False

        # Check specific permissions
        if user.permissions:
            permissions = user.permissions
            entity_type, action = required_permission.split('_', 1)
            return permissions.get(entity_type, []) and action in permissions[entity_type]

        return False

    def log_admin_activity(
        self,
        admin_user_id: uuid.UUID,
        action: str,
        entity_type: str,
        entity_id: Optional[uuid.UUID] = None,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ):
        """Log admin activity for audit trail"""
        log = AdminActivityLog(
            admin_user_id=admin_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.db.add(log)
        self.db.commit()

    # Product Management
    async def update_product_price(
        self,
        admin_user_id: uuid.UUID,
        product_id: str,
        new_price: float,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Product:
        """Update product price with audit logging"""
        if not self.check_admin_permissions(admin_user_id, "products_update"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        try:
            product_uuid = uuid.UUID(product_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

        product = self.db.query(Product).filter(Product.id == product_uuid).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        old_price = product.regular_price
        product.regular_price = new_price
        product.updated_at = datetime.now(timezone.utc)

        # Log the activity
        self.log_admin_activity(
            admin_user_id=admin_user_id,
            action="update_price",
            entity_type="product",
            entity_id=product.id,
            old_values={"regular_price": float(old_price)},
            new_values={"regular_price": new_price},
            ip_address=ip_address,
            user_agent=user_agent
        )

        self.db.commit()
        self.db.refresh(product)

        # Clear product cache
        await redis_service.delete(f"product:{product_id}")

        return product

    async def update_product_stock(
        self,
        admin_user_id: uuid.UUID,
        product_id: str,
        new_stock: int,
        operation: str = "adjustment",
        reason: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Product:
        """Update product stock with inventory logging"""
        if not self.check_admin_permissions(admin_user_id, "products_update"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        try:
            product_uuid = uuid.UUID(product_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

        product = self.db.query(Product).filter(Product.id == product_uuid).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        old_stock = product.stock_quantity
        stock_change = new_stock - old_stock

        # Update product stock
        product.stock_quantity = new_stock
        product.updated_at = datetime.now(timezone.utc)

        # Create inventory log
        inventory_log = InventoryLog(
            product_id=product.id,
            operation=operation,
            quantity=stock_change,
            previous_stock=old_stock,
            new_stock=new_stock,
            reason=reason or f"Stock adjustment by admin",
            created_by=admin_user_id
        )
        self.db.add(inventory_log)

        # Check for stock alerts
        if new_stock <= product.reorder_level:
            existing_alert = self.db.query(StockAlert).filter(
                and_(
                    StockAlert.product_id == product.id,
                    StockAlert.alert_type == 'low_stock',
                    StockAlert.is_resolved == False
                )
            ).first()

            if not existing_alert:
                alert = StockAlert(
                    product_id=product.id,
                    alert_type='low_stock',
                    threshold_value=product.reorder_level,
                    current_stock=new_stock
                )
                self.db.add(alert)

        # Log admin activity
        self.log_admin_activity(
            admin_user_id=admin_user_id,
            action="update_stock",
            entity_type="product",
            entity_id=product.id,
            old_values={"stock_quantity": old_stock},
            new_values={"stock_quantity": new_stock},
            ip_address=ip_address,
            user_agent=user_agent
        )

        self.db.commit()
        self.db.refresh(product)

        # Clear cache
        await redis_service.delete(f"product:{product_id}")

        return product

    async def bulk_update_products(
        self,
        admin_user_id: uuid.UUID,
        updates: List[Dict[str, Any]],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> List[Product]:
        """Bulk update multiple products"""
        if not self.check_admin_permissions(admin_user_id, "products_update"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        updated_products = []
        for update in updates:
            product_id = update.get('product_id')
            if not product_id:
                continue

            try:
                product_uuid = uuid.UUID(product_id)
                product = self.db.query(Product).filter(Product.id == product_uuid).first()

                if product:
                    old_values = {
                        "regular_price": float(product.regular_price),
                        "stock_quantity": product.stock_quantity,
                        "is_active": product.is_active
                    }

                    # Update fields
                    if 'regular_price' in update:
                        product.regular_price = update['regular_price']
                    if 'stock_quantity' in update:
                        product.stock_quantity = update['stock_quantity']
                    if 'is_active' in update:
                        product.is_active = update['is_active']

                    product.updated_at = datetime.now(timezone.utc)
                    updated_products.append(product)

                    # Log activity
                    self.log_admin_activity(
                        admin_user_id=admin_user_id,
                        action="bulk_update",
                        entity_type="product",
                        entity_id=product.id,
                        old_values=old_values,
                        new_values=update,
                        ip_address=ip_address,
                        user_agent=user_agent
                    )

                    # Clear cache
                    await redis_service.delete(f"product:{product_id}")

            except ValueError:
                continue  # Skip invalid product IDs

        self.db.commit()
        return updated_products

    # Discount Management
    async def create_discount(
        self,
        admin_user_id: uuid.UUID,
        discount_data: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Discount:
        """Create a new discount"""
        if not self.check_admin_permissions(admin_user_id, "discounts_create"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        discount = Discount(
            name=discount_data['name'],
            description=discount_data.get('description'),
            type=discount_data['type'],
            value=discount_data['value'],
            min_order_amount=discount_data.get('min_order_amount'),
            max_discount_amount=discount_data.get('max_discount_amount'),
            applicable_to=discount_data.get('applicable_to', 'all'),
            applicable_ids=discount_data.get('applicable_ids'),
            usage_limit=discount_data.get('usage_limit'),
            user_limit=discount_data.get('user_limit'),
            is_active=discount_data.get('is_active', True),
            is_public=discount_data.get('is_public', True),
            start_date=discount_data.get('start_date'),
            end_date=discount_data.get('end_date'),
            created_by=admin_user_id
        )

        self.db.add(discount)
        self.db.commit()
        self.db.refresh(discount)

        # Log activity
        self.log_admin_activity(
            admin_user_id=admin_user_id,
            action="create_discount",
            entity_type="discount",
            entity_id=discount.id,
            new_values=discount_data,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Clear discount cache
        await redis_service.delete("active_discounts")

        return discount

    async def update_discount(
        self,
        admin_user_id: uuid.UUID,
        discount_id: str,
        update_data: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Discount:
        """Update an existing discount"""
        if not self.check_admin_permissions(admin_user_id, "discounts_update"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        try:
            discount_uuid = uuid.UUID(discount_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid discount ID format"
            )

        discount = self.db.query(Discount).filter(Discount.id == discount_uuid).first()
        if not discount:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Discount not found"
            )

        old_values = {
            "name": discount.name,
            "type": discount.type,
            "value": discount.value,
            "is_active": discount.is_active
        }

        # Update fields
        for field, value in update_data.items():
            if hasattr(discount, field):
                setattr(discount, field, value)

        discount.updated_at = datetime.now(timezone.utc)

        # Log activity
        self.log_admin_activity(
            admin_user_id=admin_user_id,
            action="update_discount",
            entity_type="discount",
            entity_id=discount.id,
            old_values=old_values,
            new_values=update_data,
            ip_address=ip_address,
            user_agent=user_agent
        )

        self.db.commit()
        self.db.refresh(discount)

        # Clear cache
        await redis_service.delete("active_discounts")

        return discount

    async def create_flash_sale(
        self,
        admin_user_id: uuid.UUID,
        sale_data: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> FlashSale:
        """Create a flash sale"""
        if not self.check_admin_permissions(admin_user_id, "discounts_create"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        flash_sale = FlashSale(
            name=sale_data['name'],
            description=sale_data.get('description'),
            product_id=sale_data.get('product_id'),
            category_id=sale_data.get('category_id'),
            original_price=sale_data['original_price'],
            sale_price=sale_data['sale_price'],
            stock_limit=sale_data.get('stock_limit'),
            start_time=sale_data['start_time'],
            end_time=sale_data['end_time'],
            created_by=admin_user_id
        )

        self.db.add(flash_sale)
        self.db.commit()
        self.db.refresh(flash_sale)

        # Log activity
        self.log_admin_activity(
            admin_user_id=admin_user_id,
            action="create_flash_sale",
            entity_type="flash_sale",
            entity_id=flash_sale.id,
            new_values=sale_data,
            ip_address=ip_address,
            user_agent=user_agent
        )

        # Clear cache
        await redis_service.delete("active_flash_sales")

        return flash_sale

    # Analytics and Reporting
    def get_inventory_report(
        self,
        admin_user_id: uuid.UUID,
        low_stock_threshold: Optional[int] = None
    ) -> Dict[str, Any]:
        """Get comprehensive inventory report"""
        if not self.check_admin_permissions(admin_user_id, "products_read"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        # Total products
        total_products = self.db.query(func.count(Product.id)).scalar()

        # Low stock products
        if low_stock_threshold:
            low_stock_query = self.db.query(Product).filter(
                Product.stock_quantity <= low_stock_threshold
            )
        else:
            low_stock_query = self.db.query(Product).filter(
                Product.stock_quantity <= Product.reorder_level
            )

        low_stock_products = low_stock_query.all()
        low_stock_count = len(low_stock_products)

        # Out of stock products
        out_of_stock_count = self.db.query(func.count(Product.id)).filter(
            Product.stock_quantity == 0
        ).scalar()

        # Total inventory value
        total_value = self.db.query(
            func.sum(Product.regular_price * Product.stock_quantity)
        ).filter(Product.stock_quantity > 0).scalar() or 0

        # Recent inventory changes
        recent_logs = self.db.query(InventoryLog).order_by(
            desc(InventoryLog.created_at)
        ).limit(10).all()

        return {
            "total_products": total_products,
            "low_stock_products": low_stock_count,
            "out_of_stock_products": out_of_stock_count,
            "total_inventory_value": float(total_value),
            "low_stock_items": [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "current_stock": p.stock_quantity,
                    "reorder_level": p.reorder_level
                }
                for p in low_stock_products
            ],
            "recent_changes": [
                {
                    "product_name": log.product.name if log.product else "Unknown",
                    "operation": log.operation,
                    "quantity": log.quantity,
                    "reason": log.reason,
                    "created_at": log.created_at.isoformat()
                }
                for log in recent_logs
            ]
        }

    def get_sales_performance(
        self,
        admin_user_id: uuid.UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get sales performance analytics"""
        if not self.check_admin_permissions(admin_user_id, "analytics_read"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        # This is a placeholder - would integrate with orders table in full implementation
        return {
            "total_revenue": 0,
            "total_orders": 0,
            "average_order_value": 0,
            "top_selling_products": [],
            "period": {
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None
            }
        }

    def get_admin_dashboard_data(self, admin_user_id: uuid.UUID) -> Dict[str, Any]:
        """Get comprehensive admin dashboard data"""
        if not self.check_admin_permissions(admin_user_id, "analytics_read"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        # Key metrics
        total_products = self.db.query(func.count(Product.id)).scalar()
        active_products = self.db.query(func.count(Product.id)).filter(
            Product.is_active == True
        ).scalar()
        total_categories = self.db.query(func.count(Category.id)).scalar()

        # Active discounts and flash sales
        active_discounts = self.db.query(func.count(Discount.id)).filter(
            and_(
                Discount.is_active == True,
                or_(
                    Discount.start_date <= datetime.now(timezone.utc),
                    Discount.start_date.is_(None)
                ),
                or_(
                    Discount.end_date >= datetime.now(timezone.utc),
                    Discount.end_date.is_(None)
                )
            )
        ).scalar()

        active_flash_sales = self.db.query(func.count(FlashSale.id)).filter(
            and_(
                FlashSale.is_active == True,
                FlashSale.start_time <= datetime.now(timezone.utc),
                FlashSale.end_time >= datetime.now(timezone.utc)
            )
        ).scalar()

        # Stock alerts
        pending_alerts = self.db.query(func.count(StockAlert.id)).filter(
            StockAlert.is_resolved == False
        ).scalar()

        # Recent activities
        recent_activities = self.db.query(AdminActivityLog).order_by(
            desc(AdminActivityLog.created_at)
        ).limit(10).all()

        return {
            "products": {
                "total": total_products,
                "active": active_products,
                "inactive": total_products - active_products
            },
            "categories": total_categories,
            "promotions": {
                "active_discounts": active_discounts,
                "active_flash_sales": active_flash_sales
            },
            "inventory": {
                "pending_alerts": pending_alerts
            },
            "recent_activities": [
                {
                    "action": activity.action,
                    "entity_type": activity.entity_type,
                    "admin_user": activity.admin_user.full_name if activity.admin_user else "Unknown",
                    "created_at": activity.created_at.isoformat()
                }
                for activity in recent_activities
            ]
        }