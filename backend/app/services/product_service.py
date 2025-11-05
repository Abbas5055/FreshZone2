from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc
from fastapi import HTTPException, status
import uuid

from ..models import Product, Category, ProductAttribute
from ..database import redis_service
from ..schemas.product import ProductResponse, CategoryResponse, CartItemResponse

class ProductService:

    def __init__(self, db: Session):
        self.db = db

    async def get_categories(self, active_only: bool = True) -> List[CategoryResponse]:
        """Get all product categories"""
        query = self.db.query(Category)
        if active_only:
            query = query.filter(Category.is_active == True)
        query = query.order_by(Category.sort_order, Category.name)

        categories = query.all()
        return [CategoryResponse.from_orm(cat) for cat in categories]

    async def get_category_by_slug(self, slug: str) -> Optional[CategoryResponse]:
        """Get category by slug"""
        category = self.db.query(Category).filter(
            and_(Category.slug == slug, Category.is_active == True)
        ).first()
        return CategoryResponse.from_orm(category) if category else None

    async def get_products(
        self,
        category_id: Optional[str] = None,
        search: Optional[str] = None,
        brand: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        is_featured: Optional[bool] = None,
        page: int = 1,
        per_page: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        """Get products with filtering and pagination"""
        query = self.db.query(Product).filter(Product.is_active == True)

        # Apply filters
        if category_id:
            query = query.filter(Product.category_id == uuid.UUID(category_id))

        if search:
            search_filter = or_(
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%"),
                Product.brand.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)

        if brand:
            query = query.filter(Product.brand.ilike(f"%{brand}%"))

        if min_price is not None:
            query = query.filter(Product.regular_price >= min_price)

        if max_price is not None:
            query = query.filter(Product.regular_price <= max_price)

        if is_featured is not None:
            query = query.filter(Product.is_featured == is_featured)

        # Apply sorting
        sort_column = getattr(Product, sort_by, Product.created_at)
        if sort_order.lower() == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(sort_column)

        # Count total results
        total = query.count()

        # Apply pagination
        offset = (page - 1) * per_page
        products = query.offset(offset).limit(per_page).all()

        product_responses = [ProductResponse.from_orm(product) for product in products]

        return {
            "products": product_responses,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }

    async def get_product_by_id(self, product_id: str) -> Optional[ProductResponse]:
        """Get product by ID"""
        try:
            product = self.db.query(Product).filter(
                and_(Product.id == uuid.UUID(product_id), Product.is_active == True)
            ).first()
            return ProductResponse.from_orm(product) if product else None
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

    async def get_product_by_slug(self, slug: str) -> Optional[ProductResponse]:
        """Get product by slug"""
        product = self.db.query(Product).filter(
            and_(Product.slug == slug, Product.is_active == True)
        ).first()
        return ProductResponse.from_orm(product) if product else None

    async def get_featured_products(self, limit: int = 10) -> List[ProductResponse]:
        """Get featured products"""
        products = self.db.query(Product).filter(
            and_(Product.is_featured == True, Product.is_active == True)
        ).order_by(desc(Product.created_at)).limit(limit).all()

        return [ProductResponse.from_orm(product) for product in products]

    async def search_products(self, query: str, limit: int = 20) -> List[ProductResponse]:
        """Search products by name, description, or brand"""
        search_filter = or_(
            Product.name.ilike(f"%{query}%"),
            Product.description.ilike(f"%{query}%"),
            Product.brand.ilike(f"%{query}%")
        )

        products = self.db.query(Product).filter(
            and_(search_filter, Product.is_active == True)
        ).order_by(desc(Product.created_at)).limit(limit).all()

        return [ProductResponse.from_orm(product) for product in products]

    async def get_product_attributes(self, product_id: str) -> List[Dict[str, Any]]:
        """Get product attributes"""
        try:
            attributes = self.db.query(ProductAttribute).filter(
                ProductAttribute.product_id == uuid.UUID(product_id)
            ).all()

            return [
                {
                    "name": attr.attribute_name,
                    "value": attr.attribute_value
                }
                for attr in attributes
            ]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

    async def get_cart(self, user_id: str) -> Dict[str, Any]:
        """Get user's shopping cart from Redis"""
        cart_data = await redis_service.get_cart(user_id)
        if not cart_data:
            return {
                "items": [],
                "subtotal": 0.0,
                "tax_amount": 0.0,
                "delivery_fee": 0.0,
                "total_amount": 0.0
            }

        # Calculate totals
        subtotal = sum(item["total_price"] for item in cart_data.get("items", []))
        tax_amount = subtotal * 0.05  # 5% tax
        delivery_fee = 30.0 if subtotal < 500 else 0.0  # Free delivery over ₹500
        total_amount = subtotal + tax_amount + delivery_fee

        return {
            "items": cart_data.get("items", []),
            "subtotal": subtotal,
            "tax_amount": tax_amount,
            "delivery_fee": delivery_fee,
            "total_amount": total_amount
        }

    async def add_to_cart(self, user_id: str, product_id: str, quantity: int) -> Dict[str, Any]:
        """Add item to user's shopping cart"""
        # Validate product exists and has sufficient stock
        try:
            product_uuid = uuid.UUID(product_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

        product = self.db.query(Product).filter(
            and_(Product.id == product_uuid, Product.is_active == True)
        ).first()

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        if product.stock_quantity < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product.stock_quantity}"
            )

        # Get current cart
        cart_data = await redis_service.get_cart(user_id) or {"items": []}

        # Check if product already in cart
        existing_item = None
        for item in cart_data["items"]:
            if item["product_id"] == product_id:
                existing_item = item
                break

        if existing_item:
            # Update quantity
            new_quantity = existing_item["quantity"] + quantity
            if product.stock_quantity < new_quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock. Available: {product.stock_quantity}"
                )
            existing_item["quantity"] = new_quantity
            existing_item["total_price"] = new_quantity * float(product.regular_price)
        else:
            # Add new item
            new_item = {
                "product_id": product_id,
                "name": product.name,
                "quantity": quantity,
                "unit_price": float(product.regular_price),
                "total_price": quantity * float(product.regular_price),
                "image_url": product.image_urls[0] if product.image_urls else None
            }
            cart_data["items"].append(new_item)

        # Save updated cart
        await redis_service.set_cart(user_id, cart_data)

        # Return updated cart with totals
        return await self.get_cart(user_id)

    async def update_cart_item(self, user_id: str, product_id: str, quantity: int) -> Dict[str, Any]:
        """Update cart item quantity"""
        if quantity <= 0:
            return await self.remove_from_cart(user_id, product_id)

        # Validate product exists and has sufficient stock
        try:
            product_uuid = uuid.UUID(product_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid product ID format"
            )

        product = self.db.query(Product).filter(
            and_(Product.id == product_uuid, Product.is_active == True)
        ).first()

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        if product.stock_quantity < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product.stock_quantity}"
            )

        # Get current cart
        cart_data = await redis_service.get_cart(user_id)
        if not cart_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Find and update item
        item_found = False
        for item in cart_data["items"]:
            if item["product_id"] == product_id:
                item["quantity"] = quantity
                item["total_price"] = quantity * float(product.regular_price)
                item_found = True
                break

        if not item_found:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Item not found in cart"
            )

        # Save updated cart
        await redis_service.set_cart(user_id, cart_data)

        # Return updated cart with totals
        return await self.get_cart(user_id)

    async def remove_from_cart(self, user_id: str, product_id: str) -> Dict[str, Any]:
        """Remove item from user's shopping cart"""
        # Get current cart
        cart_data = await redis_service.get_cart(user_id)
        if not cart_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Remove item
        original_length = len(cart_data["items"])
        cart_data["items"] = [
            item for item in cart_data["items"]
            if item["product_id"] != product_id
        ]

        if len(cart_data["items"]) == original_length:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Item not found in cart"
            )

        # Save updated cart
        await redis_service.set_cart(user_id, cart_data)

        # Return updated cart with totals
        return await self.get_cart(user_id)

    async def clear_cart(self, user_id: str) -> bool:
        """Clear user's shopping cart"""
        await redis_service.delete(f"cart:{user_id}")
        return True