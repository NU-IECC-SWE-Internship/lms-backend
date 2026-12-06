import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Quiz(models.Model):
    """Represents a quiz attached to a lesson."""

    quiz_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='quizzes',
        db_column='lesson_id',
    )
    title = models.CharField(max_length=255)
    time_limit_minutes = models.PositiveIntegerField(null=True, blank=True)
    max_attempts = models.PositiveIntegerField(null=True, blank=True)
    passing_score = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )

    class Meta:
        db_table = 'quiz'
        ordering = ['title']
        verbose_name_plural = 'quizzes'

    def __str__(self) -> str:
        return str(self.title)


class Question(models.Model):
    """Represents a question within a quiz."""

    class QuestionType(models.TextChoices):
        MULTIPLE_CHOICE = 'multiple_choice', 'Multiple Choice'
        MULTI_SELECT = 'multi_select', 'Multi Select'
        TRUE_FALSE = 'true_false', 'True / False'
        SHORT_ANSWER = 'short_answer', 'Short Answer'
        NUMERIC = 'numeric', 'Numeric'
        ESSAY = 'essay', 'Essay'
        FILE_UPLOAD = 'file_upload', 'File Upload'

    question_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions',
        db_column='quiz_id',
    )
    question_text = models.TextField()
    question_type = models.CharField(max_length=50, choices=QuestionType.choices)
    points = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    position = models.PositiveIntegerField(default=0)
    is_case_sensitive = models.BooleanField(default=False)
    numeric_tolerance = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        null=True,
        blank=True,
    )
    explanation = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'question'
        ordering = ['position', 'question_id']

    def __str__(self) -> str:
        return f'[{self.question_type}] {str(self.question_text)[:50]}'


class QuestionOption(models.Model):
    """Represents a selectable option for a question."""

    option_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='options',
        db_column='question_id',
    )
    option_text = models.TextField()
    is_correct = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'question_option'
        ordering = ['position', 'option_id']

    def __str__(self) -> str:
        return str(self.option_text)[:50]


class AcceptedAnswer(models.Model):
    """Represents an accepted answer pattern or numeric target for a question."""

    class MatchMode(models.TextChoices):
        EXACT = 'exact', 'Exact'
        CONTAINS = 'contains', 'Contains'
        REGEX = 'regex', 'Regex'
        NUMERIC = 'numeric', 'Numeric'

    accepted_answer_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='accepted_answers',
        db_column='question_id',
    )
    answer_value = models.CharField(max_length=500)
    match_mode = models.CharField(
        max_length=50,
        choices=MatchMode.choices,
        default=MatchMode.EXACT,
    )

    class Meta:
        db_table = 'question_accepted_answer'

    def __str__(self) -> str:
        return f'{self.match_mode}: {self.answer_value}'


class QuizAttempt(models.Model):
    """Represents a student enrollment's attempt at a quiz."""

    class Status(models.TextChoices):
        IN_PROGRESS = 'in_progress', 'In Progress'
        SUBMITTED = 'submitted', 'Submitted'
        GRADED = 'graded', 'Graded'
        EXPIRED = 'expired', 'Expired'

    attempt_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts',
        db_column='quiz_id',
    )
    enrollment = models.ForeignKey(
        'learning.Enrollment',
        on_delete=models.CASCADE,
        related_name='quiz_attempts',
        db_column='enrollment_id',
    )
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
    )

    class Meta:
        db_table = 'quiz_attempt'
        ordering = ['-started_at']

    def __str__(self) -> str:
        return f'Attempt {self.attempt_id} ({self.status})'


class QuizAnswer(models.Model):
    """Represents a student's answer to a question within a quiz attempt."""

    class GradingStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        AUTO_GRADED = 'auto_graded', 'Auto Graded'
        MANUALLY_GRADED = 'manually_graded', 'Manually Graded'

    answer_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='answers',
        db_column='attempt_id',
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='answers',
        db_column='question_id',
    )
    answer_text = models.TextField(blank=True, default='')
    file_url = models.CharField(max_length=500, blank=True, default='')
    awarded_points = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
    )
    grading_status = models.CharField(
        max_length=50,
        choices=GradingStatus.choices,
        default=GradingStatus.PENDING,
    )
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='quiz_answer_grades',
        db_column='graded_by',
    )
    feedback = models.TextField(blank=True, default='')
    selected_options = models.ManyToManyField(
        QuestionOption,
        blank=True,
        related_name='selected_in_answers',
        db_table='quiz_answer_selection',
    )

    class Meta:
        db_table = 'quiz_answer'
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='unique_attempt_question_answer',
            ),
        ]

    def __str__(self) -> str:
        return f'Answer {self.answer_id} for question {self.question_id}'
