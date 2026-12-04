from django.db import transaction
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from .models import *


def require_active_user(actor):
    if not actor or not actor.is_authenticated:
        raise PermissionDenied("Authentication is required.")

    if not actor.is_active or actor.account_status != User.AccountStatus.ACTIVE:
        raise PermissionDenied("Your account is not active.")


def require_admin(actor):
    require_active_user(actor)

    if actor.role != User.Role.ADMIN:
        raise PermissionDenied("Only administrators can perform this action.")


def get_user(user_id):
    return User.objects.get(user_id=user_id)


#Create
@transaction.atomic
def create_student(*, email, username, password, first_name="", last_name="", phone=""):
    user = User.objects.create_user(
        email=email,
        username=username,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=User.Role.STUDENT
    )

    Student.objects.create(user=user)
    return user

@transaction.atomic
def create_instructor(*, email, username, password, first_name="", last_name="", phone="", bio="", expertise=""):

    user = User.objects.create_user(
        email=email,
        username=username,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=User.Role.INSTRUCTOR
    )

    Instructor.objects.create(user=user, bio=bio, expertise=expertise)
    return user

@transaction.atomic
def create_admin(*, actor, email, username, password, first_name="", last_name="", phone=""):
    require_admin(actor)

    user = User.objects.create_user(
        email=email,
        username=username,
        password=password,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=User.Role.ADMIN
    )

    Admin.objects.create(user=user)
    return user

#Read
def get_account(*, actor, user_id):
    require_active_user(actor)

    if actor.role != User.Role.ADMIN and str(actor.user_id) != str(user_id):
        raise PermissionDenied("You cannot access this account.")

    return User.objects.get(user_id=user_id)


def list_accounts(*, actor, role=None, account_status=None):
    require_admin(actor)
    users = User.objects.all()

    if role:
        users = users.filter(role=role)
    if account_status:
        users = users.filter(account_status=account_status)

    return users

#Update
def update_account(*, actor, user_id, **fields):
    require_active_user(actor)
    
    allowed_fields = {"username", "email", "first_name", "last_name", "phone"}
    invalid_fields = set(fields) - allowed_fields
    user = User.objects.get(user_id=user_id)

    if str(actor.user_id) != str(user_id):
        raise PermissionDenied("You can only update your own personal information.")

    if invalid_fields:
        raise ValidationError(f"Fields cannot be updated: {', '.join(invalid_fields)}")

    for field, value in fields.items():
        setattr(user, field, value)

    if "email" in fields:
        user.email = User.objects.normalize_email(user.email)

    user.full_clean()
    user.save()
    return user

def change_account_status(*, actor, user_id, status):
    require_admin(actor)

    valid_statuses = User.AccountStatus.values
    if status not in valid_statuses:
        raise ValidationError("Invalid account status.")

    user = User.objects.get(user_id=user_id)
    user.account_status = status
    user.is_active = (status == User.AccountStatus.ACTIVE)

    user.save(update_fields=["account_status", "is_active", "updated_at"])
    return user

#Delete
def delete_account(*, actor):
    require_active_user(actor)

    actor.account_status = User.AccountStatus.DELETED
    actor.is_active = False
    actor.deleted_at = timezone.now()

    actor.save(update_fields=["account_status", "is_active", "deleted_at", "updated_at"])
    return actor


def restore_account(*, actor, user_id):
    require_admin(actor)

    user = User.objects.get(user_id=user_id, account_status=User.AccountStatus.DELETED)

    user.account_status = User.AccountStatus.ACTIVE
    user.is_active = True
    user.deleted_at = None

    user.save(update_fields=["account_status", "is_active", "deleted_at", "updated_at"])

    return user