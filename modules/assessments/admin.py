from django.contrib import admin

from .models import (
    AcceptedAnswer,
    Assignment,
    Grade,
    Question,
    QuestionOption,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    Submission,
)


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'assignment_id',
        'title',
        'lesson_id',
        'max_score',
        'due_at',
        'allow_late_submission',
        'late_penalty_percent',
    )
    search_fields = ('title',)
    list_filter = ('due_at', 'allow_late_submission')


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('submission_id', 'assignment', 'enrollment_id', 'status', 'submitted_at')
    list_filter = ('status', 'submitted_at')


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ('grade_id', 'submission', 'score', 'graded_by', 'graded_at')
    list_filter = ('graded_at',)


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('quiz_id', 'title', 'lesson_id', 'time_limit_minutes', 'max_attempts', 'passing_score')
    search_fields = ('title',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('question_id', 'quiz', 'question_type', 'points', 'position')
    list_filter = ('question_type',)


@admin.register(QuestionOption)
class QuestionOptionAdmin(admin.ModelAdmin):
    list_display = ('option_id', 'question', 'option_text', 'is_correct', 'position')
    list_filter = ('is_correct',)


@admin.register(AcceptedAnswer)
class AcceptedAnswerAdmin(admin.ModelAdmin):
    list_display = ('accepted_answer_id', 'question', 'answer_value', 'match_mode')
    list_filter = ('match_mode',)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('attempt_id', 'quiz', 'enrollment_id', 'status', 'score', 'started_at', 'submitted_at')
    list_filter = ('status',)


@admin.register(QuizAnswer)
class QuizAnswerAdmin(admin.ModelAdmin):
    list_display = ('answer_id', 'attempt', 'question', 'awarded_points', 'grading_status', 'graded_by')
    list_filter = ('grading_status',)
    filter_horizontal = ('selected_options',)
