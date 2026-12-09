from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from modules.accounts.models import User
from modules.accounts.services import require_active_user, require_admin
from modules.courses.models import Course
from modules.learning.models import Enrollment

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


def _require_student(actor):
    require_active_user(actor)
    if actor.role != User.Role.STUDENT:
        raise PermissionDenied("Only students can perform this action.")
    return actor.student_profile


def _get_or_create_cart(student):
    cart, _ = Cart.objects.get_or_create(student=student)
    return cart


def _get_or_create_wishlist(student):
    wishlist, _ = Wishlist.objects.get_or_create(student=student)
    return wishlist


def _require_published_course(course_id):
    try:
        course = Course.objects.get(course_id=course_id)
    except Course.DoesNotExist as exc:
        raise ValidationError("Course not found.") from exc

    if course.status != Course.Status.PUBLISHED:
        raise ValidationError("Only published courses can be purchased.")

    return course


def _calculate_discount(subtotal, coupon):
    if coupon.discount_type == Coupon.DiscountType.PERCENT:
        discount = (subtotal * coupon.discount_value) / Decimal("100")
    else:
        discount = coupon.discount_value

    if discount < 0:
        raise ValidationError("Discount cannot be negative.")

    return min(discount, subtotal)


def _validate_coupon(coupon, *, now=None):
    now = now or timezone.now()

    if not coupon.is_active:
        raise ValidationError("Coupon is not active.")
    if now < coupon.valid_from or now > coupon.valid_to:
        raise ValidationError("Coupon is not valid at this time.")


# ---------------------------------------------------------------------------
# Wishlist
# ---------------------------------------------------------------------------

def get_wishlist(*, actor):
    student = _require_student(actor)
    wishlist = _get_or_create_wishlist(student)
    return wishlist.items.select_related("course").all()


@transaction.atomic
def add_to_wishlist(*, actor, course_id):
    student = _require_student(actor)
    course = _require_published_course(course_id)
    wishlist = _get_or_create_wishlist(student)

    item, created = WishlistItem.objects.get_or_create(
        wishlist=wishlist,
        course=course,
    )
    if not created:
        raise ValidationError("Course is already in the wishlist.")
    return item


@transaction.atomic
def remove_from_wishlist(*, actor, course_id):
    student = _require_student(actor)
    wishlist = _get_or_create_wishlist(student)

    deleted, _ = WishlistItem.objects.filter(
        wishlist=wishlist,
        course_id=course_id,
    ).delete()
    if not deleted:
        raise ValidationError("Course is not in the wishlist.")


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------

def get_cart(*, actor):
    student = _require_student(actor)
    cart = _get_or_create_cart(student)
    return cart.items.select_related("course").all()


@transaction.atomic
def add_to_cart(*, actor, course_id):
    student = _require_student(actor)
    course = _require_published_course(course_id)
    cart = _get_or_create_cart(student)

    if Enrollment.objects.filter(student=student, course=course).exists():
        raise ValidationError("You are already enrolled in this course.")

    item, created = CartItem.objects.get_or_create(cart=cart, course=course)
    if not created:
        raise ValidationError("Course is already in the cart.")
    return item


@transaction.atomic
def remove_from_cart(*, actor, course_id):
    student = _require_student(actor)
    cart = _get_or_create_cart(student)

    deleted, _ = CartItem.objects.filter(
        cart=cart,
        course_id=course_id,
    ).delete()
    if not deleted:
        raise ValidationError("Course is not in the cart.")


@transaction.atomic
def clear_cart(*, actor):
    student = _require_student(actor)
    cart = _get_or_create_cart(student)
    cart.items.all().delete()
    return cart


# ---------------------------------------------------------------------------
# Coupons (admin)
# ---------------------------------------------------------------------------

@transaction.atomic
def create_coupon(
    *,
    actor,
    code,
    discount_type,
    discount_value,
    valid_from,
    valid_to,
    is_active=True,
):
    require_admin(actor)

    if discount_type not in Coupon.DiscountType.values:
        raise ValidationError("Invalid discount type.")
    if Decimal(discount_value) <= 0:
        raise ValidationError("Discount value must be greater than zero.")
    if (
        discount_type == Coupon.DiscountType.PERCENT
        and Decimal(discount_value) > Decimal("100")
    ):
        raise ValidationError("Percent discount cannot exceed 100.")
    if valid_to <= valid_from:
        raise ValidationError("valid_to must be after valid_from.")

    return Coupon.objects.create(
        code=code.strip().upper(),
        discount_type=discount_type,
        discount_value=discount_value,
        valid_from=valid_from,
        valid_to=valid_to,
        is_active=is_active,
    )


def list_coupons(*, actor, active_only=False):
    require_admin(actor)
    coupons = Coupon.objects.all().order_by("-created_at")
    if active_only:
        coupons = coupons.filter(is_active=True)
    return coupons


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

@transaction.atomic
def create_order_from_cart(*, actor, coupon_code=None):
    student = _require_student(actor)
    cart = _get_or_create_cart(student)
    items = list(cart.items.select_related("course"))

    if not items:
        raise ValidationError("Cart is empty.")

    subtotal = sum((item.course.price for item in items), Decimal("0.00"))
    discount_total = Decimal("0.00")
    coupon = None

    if coupon_code:
        try:
            coupon = Coupon.objects.get(code=coupon_code.strip().upper())
        except Coupon.DoesNotExist as exc:
            raise ValidationError("Invalid coupon code.") from exc
        _validate_coupon(coupon)
        discount_total = _calculate_discount(subtotal, coupon)

    total_amount = subtotal - discount_total

    order = Order.objects.create(
        student=student,
        cart=cart,
        status=Order.Status.PENDING,
        subtotal=subtotal,
        discount_total=discount_total,
        total_amount=total_amount,
    )

    OrderItem.objects.bulk_create(
        [
            OrderItem(
                order=order,
                course=item.course,
                unit_price=item.course.price,
            )
            for item in items
        ]
    )

    if coupon:
        OrderCoupon.objects.create(
            order=order,
            coupon=coupon,
            discount_amount=discount_total,
        )

    cart.items.all().delete()
    return order


def get_order(*, actor, order_id):
    require_active_user(actor)

    try:
        order = Order.objects.prefetch_related("items__course", "applied_coupons").get(
            order_id=order_id
        )
    except Order.DoesNotExist as exc:
        raise ValidationError("Order not found.") from exc

    if actor.role != User.Role.ADMIN and order.student_id != actor.user_id:
        raise PermissionDenied("You cannot access this order.")

    return order


def list_orders(*, actor, status=None):
    require_active_user(actor)

    if actor.role == User.Role.ADMIN:
        orders = Order.objects.all()
    elif actor.role == User.Role.STUDENT:
        orders = Order.objects.filter(student=actor.student_profile)
    else:
        raise PermissionDenied("Only students or admins can list orders.")

    if status:
        if status not in Order.Status.values:
            raise ValidationError("Invalid order status.")
        orders = orders.filter(status=status)

    return orders.order_by("-created_at")


@transaction.atomic
def cancel_order(*, actor, order_id):
    order = get_order(actor=actor, order_id=order_id)

    if order.status != Order.Status.PENDING:
        raise ValidationError("Only pending orders can be cancelled.")

    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return order


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

@transaction.atomic
def create_payment(*, actor, order_id, provider="", provider_reference=""):
    order = get_order(actor=actor, order_id=order_id)

    if order.status != Order.Status.PENDING:
        raise ValidationError("Payments can only be created for pending orders.")

    return Payment.objects.create(
        order=order,
        amount=order.total_amount,
        status=Payment.Status.PENDING,
        provider=provider,
        provider_reference=provider_reference,
    )


@transaction.atomic
def mark_payment_succeeded(*, actor, payment_id):
    require_admin(actor)

    try:
        payment = Payment.objects.select_related("order").get(payment_id=payment_id)
    except Payment.DoesNotExist as exc:
        raise ValidationError("Payment not found.") from exc

    if payment.status == Payment.Status.SUCCEEDED:
        return payment

    if payment.status not in (Payment.Status.PENDING, Payment.Status.FAILED):
        raise ValidationError("Payment cannot be marked as succeeded.")

    payment.status = Payment.Status.SUCCEEDED
    payment.paid_at = timezone.now()
    payment.save(update_fields=["status", "paid_at", "updated_at"])

    order = payment.order
    order.status = Order.Status.PAID
    order.save(update_fields=["status", "updated_at"])

    for item in order.items.select_related("course"):
        Enrollment.objects.get_or_create(
            student=order.student,
            course=item.course,
            defaults={"status": Enrollment.Status.ACTIVE},
        )

    return payment


@transaction.atomic
def mark_payment_failed(*, actor, payment_id):
    require_admin(actor)

    try:
        payment = Payment.objects.select_related("order").get(payment_id=payment_id)
    except Payment.DoesNotExist as exc:
        raise ValidationError("Payment not found.") from exc

    if payment.status == Payment.Status.SUCCEEDED:
        raise ValidationError("Succeeded payments cannot be marked as failed.")

    payment.status = Payment.Status.FAILED
    payment.save(update_fields=["status", "updated_at"])

    order = payment.order
    if order.status == Order.Status.PENDING:
        order.status = Order.Status.FAILED
        order.save(update_fields=["status", "updated_at"])

    return payment
