from django.test import TestCase
from django.core.exceptions import PermissionDenied, ValidationError

from modules.accounts.models import *
from modules.accounts.services import *


class UserServiceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.com",
            username="admin",
            password="Admin123!",
            role=User.Role.ADMIN
        )
        self.admin.is_staff = True
        self.admin.is_superuser = True
        self.admin.save()

        self.student = create_student(
            email="student@test.com",
            username="student",
            password="Student123!"
        )

        self.instructor = create_instructor(
            email="instructor@test.com",
            username="instructor",
            password="Instructor123!"
        )
        
    def test_create_student(self):
        user = create_student(
            email="newstudent@test.com",
            username="newstudent",
            password="Test123!"
        )

        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(
            Student.objects.filter(user=user).exists()
        )

    def test_create_instructor(self):
        user = create_instructor(
            email="newinstructor@test.com",
            username="newinstructor",
            password="Test123!",
            bio="Python instructor",
            expertise="Python"
        )

        self.assertEqual(user.role, User.Role.INSTRUCTOR)

        self.assertTrue(
            Instructor.objects.filter(user=user).exists()
        )

        self.assertEqual(
            user.instructor_profile.verification_status,
            Instructor.VerificationStatus.PENDING
        )

    def test_create_admin(self):
        user = create_admin(
            actor=self.admin,
            email="newadmin@test.com",
            username="newadmin",
            password="Test123!"
        )

        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(Admin.objects.filter(user=user).exists())
    
    #auth test:
    def test_student_cannot_access_admin_function(self):
        with self.assertRaises(PermissionDenied):
            require_admin(self.student)

    def test_admin_can_access_admin_function(self):
        require_admin(self.admin)

    def test_inactive_user_cannot_access_system(self):
        self.student.account_status = User.AccountStatus.SUSPENDED
        self.student.is_active = False
        self.student.save()

        with self.assertRaises(PermissionDenied):
            require_active_user(self.student)
    
    def test_student_cannot_access_another_account(self):
        another_student = create_student(
            email="another@test.com",
            username="another",
            password="Test123!"
        )

        with self.assertRaises(PermissionDenied):
            get_account(
                actor=self.student,
                user_id=another_student.user_id
            )
    def test_update_account(self):
        updated_user = update_account(
            actor=self.student,
            user_id=self.student.user_id,
            first_name="Ahmed",
            last_name="Ali"
        )

        self.assertEqual(updated_user.first_name, "Ahmed")
        self.assertEqual(updated_user.last_name, "Ali")

    def test_user_cannot_update_role(self):
        with self.assertRaises(ValidationError):
            update_account(
                actor=self.student,
                user_id=self.student.user_id,
                role=User.Role.ADMIN
            )

    def test_user_cannot_update_another_account(self):
        another_student = create_student(
            email="another@test.com",
            username="another",
            password="Test123!"
        )

        with self.assertRaises(PermissionDenied):
            update_account(
                actor=self.student,
                user_id=another_student.user_id,
                first_name="Changed"
            )
            
    def test_admin_can_suspend_account(self):
        user = change_account_status(
            actor=self.admin,
            user_id=self.student.user_id,
            status=User.AccountStatus.SUSPENDED
        )

        self.assertEqual(
            user.account_status,
            User.AccountStatus.SUSPENDED
        )

        self.assertFalse(user.is_active)

    def test_invalid_account_status(self):
        with self.assertRaises(ValidationError):
            change_account_status(
                actor=self.admin,
                user_id=self.student.user_id,
                status="INVALID"
            )
            
    def test_delete_account(self):
        user = delete_account(actor=self.student)

        self.assertEqual(
            user.account_status,
            User.AccountStatus.DELETED
        )

        self.assertFalse(user.is_active)
        self.assertIsNotNone(user.deleted_at)

    def test_restore_account(self):
        delete_account(actor=self.student)

        restored_user = restore_account(
            actor=self.admin,
            user_id=self.student.user_id
        )

        self.assertEqual(
            restored_user.account_status,
            User.AccountStatus.ACTIVE
        )

        self.assertTrue(restored_user.is_active)
        self.assertIsNone(restored_user.deleted_at)
        
