import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Assignment(models.Model):
    """Represents a lesson assignment that students can submit work for."""

    assignment_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='assignments',
        db_column='lesson_id',
    )
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True, default='')
    files_url = models.JSONField(default=list, blank=True)
    max_score = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    due_at = models.DateTimeField(null=True, blank=True)
    allow_late_submission = models.BooleanField(default=True)
    late_penalty_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[
            MinValueValidator(Decimal('0.00')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )

    class Meta:
        db_table = 'assignment'
        ordering = ['due_at', 'title']

    def __str__(self) -> str:
        return str(self.title)


class Submission(models.Model):
    """Represents a student's single submission for an assignment."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SUBMITTED = 'submitted', 'Submitted'
        LATE = 'late', 'Late'
        GRADED = 'graded', 'Graded'
        RETURNED = 'returned', 'Returned'

    submission_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
        db_column='assignment_id',
    )
    enrollment = models.ForeignKey(
        'learning.Enrollment',
        on_delete=models.CASCADE,
        related_name='submissions',
        db_column='enrollment_id',
    )
    file_url = models.CharField(max_length=500, blank=True, default='')
    answer_text = models.TextField(blank=True, default='')
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.SUBMITTED,
    )
    score = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    feedback = models.TextField(blank=True, default='')
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submission_grades',
        db_column='graded_by',
    )
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'submission'
        ordering = ['-submitted_at']
        constraints = [
            models.UniqueConstraint(
                fields=['assignment', 'enrollment'],
                name='unique_assignment_enrollment_submission',
            ),
        ]

    def __str__(self) -> str:
        return f'Submission {self.submission_id} for {self.assignment_id}'
