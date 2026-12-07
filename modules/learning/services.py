from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Certificate, Enrollment, LessonProgress


def create_enrollment(*, student, course):
    enrollment = Enrollment(student=student, course=course)
    enrollment.full_clean()
    enrollment.save()
    return enrollment


def list_enrollments():
    return Enrollment.objects.order_by("-enrolled_at", "pk")


def get_enrollment(*, enrollment_id):
    return Enrollment.objects.get(pk=enrollment_id)


@transaction.atomic
def update_enrollment(*, enrollment_id, status):
    enrollment = Enrollment.objects.select_for_update().get(pk=enrollment_id)
    if status not in Enrollment.Status.values:
        raise ValidationError({"status": "Invalid enrollment status."})
    if status != Enrollment.Status.COMPLETED and Certificate.objects.filter(
        enrollment=enrollment,
    ).exists():
        raise ValidationError({"status": "Revoke the certificate before reopening the enrollment."})
    enrollment.status = status
    enrollment.completed_at = (
        enrollment.completed_at or timezone.now()
        if status == Enrollment.Status.COMPLETED
        else None
    )
    enrollment.save(update_fields=["status", "completed_at"])
    return enrollment


def delete_enrollment(*, enrollment_id):
    get_enrollment(enrollment_id=enrollment_id).delete()


def create_lesson_progress(
    *, enrollment, lesson, status=LessonProgress.Status.NOT_STARTED, last_position_seconds=0
):
    if lesson.module.course_id != enrollment.course_id:
        raise ValidationError({"lesson": "The lesson must belong to the enrolled course."})
    progress = LessonProgress(
        enrollment=enrollment,
        lesson=lesson,
        status=status,
        last_position_seconds=last_position_seconds,
        completed_at=timezone.now() if status == LessonProgress.Status.COMPLETED else None,
    )
    progress.full_clean()
    progress.save()
    return progress


def list_lesson_progress():
    return LessonProgress.objects.order_by("pk")


def get_lesson_progress(*, progress_id):
    return LessonProgress.objects.get(pk=progress_id)


@transaction.atomic
def update_lesson_progress(*, progress_id, status=None, last_position_seconds=None):
    progress = LessonProgress.objects.select_for_update().get(pk=progress_id)
    if status is not None:
        progress.status = status
    if last_position_seconds is not None:
        progress.last_position_seconds = last_position_seconds
    progress.completed_at = (
        progress.completed_at or timezone.now()
        if progress.status == LessonProgress.Status.COMPLETED
        else None
    )
    progress.full_clean()
    progress.save(update_fields=["status", "last_position_seconds", "completed_at"])
    return progress


def delete_lesson_progress(*, progress_id):
    get_lesson_progress(progress_id=progress_id).delete()


@transaction.atomic
def create_certificate(*, enrollment):
    enrollment = Enrollment.objects.select_for_update().get(pk=enrollment.pk)
    if enrollment.status != Enrollment.Status.COMPLETED:
        raise ValidationError({"enrollment": "Complete the enrollment before issuing a certificate."})
    certificate = Certificate(enrollment=enrollment)
    certificate.full_clean()
    certificate.save()
    return certificate


def list_certificates():
    return Certificate.objects.order_by("-issued_at", "pk")


def get_certificate(*, certificate_id):
    return Certificate.objects.get(pk=certificate_id)


def delete_certificate(*, certificate_id):
    get_certificate(certificate_id=certificate_id).delete()
