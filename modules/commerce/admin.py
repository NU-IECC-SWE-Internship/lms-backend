from django.contrib import admin

from .models import (
    Cart,
    CartItem,
    Coupon,
    Order,
    OrderCoupon,
    OrderItem,
    Payment,
    Wishlist,
    WishlistItem,
)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "discount_type",
        "discount_value",
        "is_active",
        "valid_from",
        "valid_to",
    )
    list_filter = ("discount_type", "is_active")
    search_fields = ("code",)


class WishlistItemInline(admin.TabularInline):
    model = WishlistItem
    extra = 0


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("wishlist_id", "student", "created_at")
    inlines = [WishlistItemInline]


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("cart_id", "student", "created_at", "updated_at")
    inlines = [CartItemInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class OrderCouponInline(admin.TabularInline):
    model = OrderCoupon
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_id",
        "student",
        "status",
        "subtotal",
        "discount_total",
        "total_amount",
        "created_at",
    )
    list_filter = ("status",)
    inlines = [OrderItemInline, OrderCouponInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "payment_id",
        "order",
        "amount",
        "status",
        "provider",
        "paid_at",
        "created_at",
    )
    list_filter = ("status", "provider")
