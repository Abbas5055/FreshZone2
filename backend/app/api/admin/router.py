from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import Optional, List
import uuid
from datetime import datetime, timezone

from ...database import get_db
from ...services.admin_service import AdminService
from ...api.auth.router import get_current_user
from ...models import User
from ...schemas.admin import (
    ProductPriceUpdate,
    ProductStockUpdate,
    BulkUpdateRequest,
    DiscountCreate,
    DiscountUpdate,
    DiscountResponse,
    FlashSaleCreate,
    FlashSaleResponse,
    AdminProductListResponse,
    AdminProductResponse,
    AdminDashboardData,
    InventoryReport,
    AdminApiResponse,
    AdminActivityResponse
)

router = APIRouter()

# Admin permission dependency
async def get_admin_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> User:
    """Ensure user has admin permissions"""
    admin_service = AdminService(db)

    if current_user.role not in ['admin', 'manager']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return current_user

# Product Management Endpoints
@router.put("/products/{product_id}/price", response_model=AdminProductResponse)
async def update_product_price(
    product_id: str,
    price_update: ProductPriceUpdate,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Update product price"""
    admin_service = AdminService(db)

    product = await admin_service.update_product_price(
        admin_user_id=current_user.id,
        product_id=product_id,
        new_price=float(price_update.regular_price),
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return AdminProductResponse.from_orm(product)

@router.put("/products/{product_id}/stock", response_model=AdminProductResponse)
async def update_product_stock(
    product_id: str,
    stock_update: ProductStockUpdate,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Update product stock"""
    admin_service = AdminService(db)

    product = await admin_service.update_product_stock(
        admin_user_id=current_user.id,
        product_id=product_id,
        new_stock=stock_update.stock_quantity,
        operation=stock_update.operation,
        reason=stock_update.reason,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return AdminProductResponse.from_orm(product)

@router.put("/products/bulk-update", response_model=AdminApiResponse)
async def bulk_update_products(
    bulk_update: BulkUpdateRequest,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Bulk update multiple products"""
    admin_service = AdminService(db)

    updated_products = await admin_service.bulk_update_products(
        admin_user_id=current_user.id,
        updates=[update.dict() for update in bulk_update.updates],
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return AdminApiResponse(
        message=f"Successfully updated {len(updated_products)} products",
        data={"updated_count": len(updated_products)}
    )

@router.get("/products", response_model=AdminProductListResponse)
async def get_admin_products(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    category_id: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    low_stock: bool = Query(False),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get products with admin-specific information"""
    from ...models import Product, Category
    from sqlalchemy import and_, or_, func

    query = db.query(
        Product,
        func.coalesce(Category.name, 'Uncategorized').label('category_name')
    ).outerjoin(Category, Product.category_id == Category.id)

    # Apply filters
    if search:
        search_filter = or_(
            Product.name.ilike(f"%{search}%"),
            Product.sku.ilike(f"%{search}%"),
            Product.brand.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    if category_id:
        try:
            query = query.filter(Product.category_id == uuid.UUID(category_id))
        except ValueError:
            pass

    if is_active is not None:
        query = query.filter(Product.is_active == is_active)

    if low_stock:
        query = query.filter(
            and_(
                Product.is_track_inventory == True,
                Product.stock_quantity <= Product.reorder_level
            )
        )

    # Count total
    total = query.count()

    # Apply pagination
    offset = (page - 1) * per_page
    products = query.offset(offset).limit(per_page).all()

    # Format response
    product_responses = []
    for product, category_name in products:
        product_dict = AdminProductResponse.from_orm(product).dict()
        product_dict['category_name'] = category_name
        product_responses.append(AdminProductResponse(**product_dict))

    return AdminProductListResponse(
        products=product_responses,
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page
    )

# Discount Management Endpoints
@router.post("/discounts", response_model=DiscountResponse)
async def create_discount(
    discount_data: DiscountCreate,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Create a new discount"""
    admin_service = AdminService(db)

    discount = await admin_service.create_discount(
        admin_user_id=current_user.id,
        discount_data=discount_data.dict(),
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return DiscountResponse.from_orm(discount)

@router.put("/discounts/{discount_id}", response_model=DiscountResponse)
async def update_discount(
    discount_id: str,
    update_data: DiscountUpdate,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Update an existing discount"""
    admin_service = AdminService(db)

    discount = await admin_service.update_discount(
        admin_user_id=current_user.id,
        discount_id=discount_id,
        update_data=update_data.dict(exclude_unset=True),
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return DiscountResponse.from_orm(discount)

@router.get("/discounts", response_model=List[DiscountResponse])
async def get_discounts(
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get all discounts"""
    from ...models import Discount

    query = db.query(Discount)

    if is_active is not None:
        query = query.filter(Discount.is_active == is_active)

    discounts = query.order_by(Discount.created_at.desc()).all()
    return [DiscountResponse.from_orm(discount) for discount in discounts]

# Flash Sale Management Endpoints
@router.post("/flash-sales", response_model=FlashSaleResponse)
async def create_flash_sale(
    sale_data: FlashSaleCreate,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Create a new flash sale"""
    admin_service = AdminService(db)

    flash_sale = await admin_service.create_flash_sale(
        admin_user_id=current_user.id,
        sale_data=sale_data.dict(),
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )

    return FlashSaleResponse.from_orm(flash_sale)

@router.get("/flash-sales", response_model=List[FlashSaleResponse])
async def get_flash_sales(
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get all flash sales"""
    from ...models import FlashSale
    from sqlalchemy import and_
    from datetime import datetime, timezone

    query = db.query(FlashSale)

    if is_active is not None:
        if is_active:
            query = query.filter(
                and_(
                    FlashSale.is_active == True,
                    FlashSale.start_time <= datetime.now(timezone.utc),
                    FlashSale.end_time >= datetime.now(timezone.utc)
                )
            )
        else:
            query = query.filter(FlashSale.is_active == False)

    flash_sales = query.order_by(FlashSale.created_at.desc()).all()
    return [FlashSaleResponse.from_orm(sale) for sale in flash_sales]

# Analytics and Reporting Endpoints
@router.get("/dashboard", response_model=AdminDashboardData)
async def get_admin_dashboard(
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get admin dashboard data"""
    admin_service = AdminService(db)

    dashboard_data = admin_service.get_admin_dashboard_data(current_user.id)
    return AdminDashboardData(**dashboard_data)

@router.get("/inventory-report", response_model=InventoryReport)
async def get_inventory_report(
    low_stock_threshold: Optional[int] = Query(None),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get comprehensive inventory report"""
    admin_service = AdminService(db)

    report = admin_service.get_inventory_report(
        admin_user_id=current_user.id,
        low_stock_threshold=low_stock_threshold
    )
    return InventoryReport(**report)

@router.get("/activity-logs", response_model=List[AdminActivityResponse])
async def get_activity_logs(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    entity_type: Optional[str] = Query(None),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get admin activity logs"""
    from ...models import AdminActivityLog, User as UserModel
    from sqlalchemy import and_

    query = db.query(
        AdminActivityLog,
        UserModel.full_name.label('admin_user_name')
    ).outerjoin(UserModel, AdminActivityLog.admin_user_id == UserModel.id)

    if entity_type:
        query = query.filter(AdminActivityLog.entity_type == entity_type)

    # Count total
    total = query.count()

    # Apply pagination
    offset = (page - 1) * per_page
    logs = query.order_by(AdminActivityLog.created_at.desc()).offset(offset).limit(per_page).all()

    # Format response
    activity_responses = []
    for log, admin_name in logs:
        log_dict = AdminActivityResponse.from_orm(log).dict()
        log_dict['admin_user_name'] = admin_name
        activity_responses.append(AdminActivityResponse(**log_dict))

    return activity_responses

# Stock Alerts Endpoints
@router.get("/stock-alerts")
async def get_stock_alerts(
    is_resolved: Optional[bool] = Query(False),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Get stock alerts"""
    from ...models import StockAlert, Product

    query = db.query(
        StockAlert,
        Product.name.label('product_name')
    ).join(Product, StockAlert.product_id == Product.id)

    if is_resolved is not None:
        query = query.filter(StockAlert.is_resolved == is_resolved)

    alerts = query.order_by(StockAlert.created_at.desc()).all()

    return [
        {
            "id": str(alert.id),
            "product_id": str(alert.product_id),
            "product_name": product_name,
            "alert_type": alert.alert_type,
            "threshold_value": alert.threshold_value,
            "current_stock": alert.current_stock,
            "is_resolved": alert.is_resolved,
            "created_at": alert.created_at.isoformat()
        }
        for alert, product_name in alerts
    ]

@router.put("/stock-alerts/{alert_id}/resolve")
async def resolve_stock_alert(
    alert_id: str,
    request: Request,
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """Resolve a stock alert"""
    from ...models import StockAlert

    try:
        alert_uuid = uuid.UUID(alert_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid alert ID format"
        )

    alert = db.query(StockAlert).filter(StockAlert.id == alert_uuid).first()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stock alert not found"
        )

    alert.is_resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    alert.resolved_by = current_user.id

    db.commit()

    return {"message": "Stock alert resolved successfully"}