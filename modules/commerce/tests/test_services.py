from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from modules.accounts.models import User
from modules.accounts.models import Admin
from modules.accounts.services import create_instructor, create_student
from modules.commerce.models import CartItem, Order, Payment, WishlistItem
from modules.commerce.services import (
    add_to_cart,
    add_to_wishlist,
    create_coupon,
    create_order_from_cart,
    create_payment,
    get_cart,
    get_order,
    mark_payment_failed,
    mark_payment_succeeded,
    remove_from_cart,
)
from modules.courses.models import Category, Course
from modules.learning.models import Enrollment


class CommerceServiceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.com",
            username="admin",
            password="Admin123!",
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        Admin.objects.get_or_create(user=self.admin)

        self.student = create_student(
            email="student@test.com",
            username="student",
            password="Student123!",
        )
        self.other_student = create_student(
            email="other@test.com",
            username="other",
            password="Student123!",
        )
        self.instructor = create_instructor(
            email="instructor@test.com",
            username="instructor",
            password="Instructor123!",
        )

        self.category = Category.objects.create(name="Programming")
        self.course = Course.objects.create(
            category=self.category,
            instructor=self.instructor.instructor_profile,
            code="PY101",
            title="Python 101",
            description="Intro",
            price=Decimal("100.00"),
            type=Course.Type.ONLINE,
            status=Course.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        self.draft_course = Course.objects.create(
            category=self.category,
            instructor=self.instructor.instructor_profile,
            code="PY000",
            title="Draft Course",
            description="Draft",
            price=Decimal("50.00"),
            type=Course.Type.ONLINE,
            status=Course.Status.DRAFT,
        )

    def test_add_and_get_cart(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        items = list(get_cart(actor=self.student))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].course_id, self.course.course_id)

    def test_cannot_add_draft_course_to_cart(self):
        with self.assertRaises(ValidationError):
            add_to_cart(actor=self.student, course_id=self.draft_course.course_id)

    def test_cannot_add_duplicate_cart_item(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        with self.assertRaises(ValidationError):
            add_to_cart(actor=self.student, course_id=self.course.course_id)

    def test_remove_from_cart(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        remove_from_cart(actor=self.student, course_id=self.course.course_id)
        self.assertEqual(get_cart(actor=self.student).count(), 0)

    def test_wishlist_add(self):
        item = add_to_wishlist(actor=self.student, course_id=self.course.course_id)
        self.assertTrue(
            WishlistItem.objects.filter(wishlist_item_id=item.wishlist_item_id).exists()
        )

    def test_create_order_from_cart_with_percent_coupon(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        now = timezone.now()
        create_coupon(
            actor=self.admin,
            code="SAVE20",
            discount_type="PERCENT",
            discount_value=Decimal("20.00"),
            valid_from=now - timedelta(days=1),
            valid_to=now + timedelta(days=30),
        )

        order = create_order_from_cart(actor=self.student, coupon_code="save20")
        self.assertEqual(order.subtotal, Decimal("100.00"))
        self.assertEqual(order.discount_total, Decimal("20.00"))
        self.assertEqual(order.total_amount, Decimal("80.00"))
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(CartItem.objects.filter(cart__student=self.student.student_profile).count(), 0)

    def test_student_cannot_access_other_order(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        order = create_order_from_cart(actor=self.student)

        with self.assertRaises(PermissionDenied):
            get_order(actor=self.other_student, order_id=order.order_id)

    def test_payment_success_enrolls_student(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        order = create_order_from_cart(actor=self.student)
        payment = create_payment(actor=self.student, order_id=order.order_id)

        mark_payment_succeeded(actor=self.admin, payment_id=payment.payment_id)

        payment.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.SUCCEEDED)
        self.assertEqual(order.status, Order.Status.PAID)
        self.assertTrue(
            Enrollment.objects.filter(
                student=self.student.student_profile,
                course=self.course,
            ).exists()
        )

    def test_payment_failed_marks_order_failed(self):
        add_to_cart(actor=self.student, course_id=self.course.course_id)
        order = create_order_from_cart(actor=self.student)
        payment = create_payment(actor=self.student, order_id=order.order_id)

        mark_payment_failed(actor=self.admin, payment_id=payment.payment_id)

        payment.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.FAILED)
        self.assertEqual(order.status, Order.Status.FAILED)

    def test_non_admin_cannot_create_coupon(self):
        now = timezone.now()
        with self.assertRaises(PermissionDenied):
            create_coupon(
                actor=self.student,
                code="NOPE",
                discount_type="FIXED",
                discount_value=Decimal("10.00"),
                valid_from=now,
                valid_to=now + timedelta(days=7),
            )
