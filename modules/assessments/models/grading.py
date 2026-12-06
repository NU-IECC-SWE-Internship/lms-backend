import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from .assignments import Submission


class Grade(models.Model):
    """Represents a grade and feedback awarded to an assignment submission."""

    grade_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.OneToOneField(
        Submission,
        on_delete=models.CASCADE,
        related_name='grade',
        db_column='submission_id',
    )
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='assignment_grades',
        db_column='graded_by',
    )
    score = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    feedback = models.TextField(blank=True, default='')
    graded_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'grade'
        ordering = ['-graded_at']

    def __str__(self) -> str:
        return f'Grade {self.score} for submission {self.submission_id}'
