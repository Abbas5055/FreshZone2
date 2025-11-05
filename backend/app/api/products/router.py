from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List

from ...database import get_db
from ...services.product_service import ProductService
from ...api.auth.router import get_current_user
from ...models import User
from ...schemas.product import (
    CategoryResponse,
    ProductResponse,
    ProductListResponse,
    CartItemRequest,
    CartResponse
)

router = APIRouter()

# Category endpoints
@router.get("/categories", response_model=List[CategoryResponse])
async def get_categories(
    active_only: bool = Query(default=True, description="Show only active categories"),
    db: Session = Depends(get_db)
):
    """Get all product categories"""
    product_service = ProductService(db)
    return await product_service.get_categories(active_only=active_only)

@router.get("/categories/{slug}", response_model=CategoryResponse)
async def get_category_by_slug(
    slug: str,
    db: Session = Depends(get_db)
):
    """Get category by slug"""
    product_service = ProductService(db)
    category = await product_service.get_category_by_slug(slug)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )
    return category

# Product endpoints
@router.get("/products", response_model=ProductListResponse)
async def get_products(
    category_id: Optional[str] = Query(None, description="Filter by category ID"),
    search: Optional[str] = Query(None, description="Search products"),
    brand: Optional[str] = Query(None, description="Filter by brand"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price"),
    is_featured: Optional[bool] = Query(None, description="Filter featured products"),
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query("created_at", description="Sort by field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    db: Session = Depends(get_db)
):
    """Get products with filtering and pagination"""
    product_service = ProductService(db)
    result = await product_service.get_products(
        category_id=category_id,
        search=search,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        is_featured=is_featured,
        page=page,
        per_page=per_page,
        sort_by=sort_by,
        sort_order=sort_order
    )
    return result

@router.get("/products/featured", response_model=List[ProductResponse])
async def get_featured_products(
    limit: int = Query(10, ge=1, le=50, description="Number of products to return"),
    db: Session = Depends(get_db)
):
    """Get featured products"""
    product_service = ProductService(db)
    return await product_service.get_featured_products(limit=limit)

@router.get("/products/search", response_model=List[ProductResponse])
async def search_products(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(20, ge=1, le=50, description="Number of results to return"),
    db: Session = Depends(get_db)
):
    """Search products"""
    product_service = ProductService(db)
    return await product_service.search_products(q, limit=limit)

@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product_by_id(
    product_id: str,
    db: Session = Depends(get_db)
):
    """Get product by ID"""
    product_service = ProductService(db)
    product = await product_service.get_product_by_id(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product

@router.get("/products/slug/{slug}", response_model=ProductResponse)
async def get_product_by_slug(
    slug: str,
    db: Session = Depends(get_db)
):
    """Get product by slug"""
    product_service = ProductService(db)
    product = await product_service.get_product_by_slug(slug)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product

@router.get("/products/{product_id}/attributes")
async def get_product_attributes(
    product_id: str,
    db: Session = Depends(get_db)
):
    """Get product attributes"""
    product_service = ProductService(db)
    attributes = await product_service.get_product_attributes(product_id)
    return {"attributes": attributes}

# Shopping cart endpoints
@router.get("/cart", response_model=CartResponse)
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's shopping cart"""
    product_service = ProductService(db)
    return await product_service.get_cart(str(current_user.id))

@router.post("/cart", response_model=CartResponse)
async def add_to_cart(
    item: CartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add item to shopping cart"""
    product_service = ProductService(db)
    return await product_service.add_to_cart(
        user_id=str(current_user.id),
        product_id=item.product_id,
        quantity=item.quantity
    )

@router.put("/cart/{product_id}", response_model=CartResponse)
async def update_cart_item(
    product_id: str,
    quantity: int = Query(..., gt=0, description="New quantity"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update cart item quantity"""
    product_service = ProductService(db)
    return await product_service.update_cart_item(
        user_id=str(current_user.id),
        product_id=product_id,
        quantity=quantity
    )

@router.delete("/cart/{product_id}", response_model=CartResponse)
async def remove_from_cart(
    product_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove item from shopping cart"""
    product_service = ProductService(db)
    return await product_service.remove_from_cart(
        user_id=str(current_user.id),
        product_id=product_id
    )

@router.delete("/cart")
async def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clear shopping cart"""
    product_service = ProductService(db)
    success = await product_service.clear_cart(str(current_user.id))
    if success:
        return {"message": "Cart cleared successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to clear cart"
        )