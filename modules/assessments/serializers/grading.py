from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from ..models import Grade, QuizAnswer, Submission
from ..services import recalculate_attempt_score


class GradeSerializer(serializers.ModelSerializer):
    """Serializer for assignment Grade CRUD operations."""

    submission_id = serializers.PrimaryKeyRelatedField(
        source='submission',
        queryset=Submission.objects.select_related('assignment').all(),
    )

    class Meta:
        model = Grade
        fields = [
            'grade_id',
            'submission_id',
            'graded_by',
            'score',
            'feedback',
            'graded_at',
        ]
        read_only_fields = ['grade_id', 'graded_at']

    def validate(self, attrs):
        submission = attrs.get(
            'submission',
            self.instance.submission if self.instance else None,
        )
        score = attrs.get('score', self.instance.score if self.instance else None)
        if submission is not None and score is not None:
            if score < Decimal('0.00'):
                raise serializers.ValidationError({'score': 'Score cannot be negative.'})
            if score > submission.assignment.max_score:
                raise serializers.ValidationError(
                    {
                        'score': (
                            f'Score ({score}) cannot exceed assignment max_score '
                            f'({submission.assignment.max_score}).'
                        )
                    }
                )
        if self.instance is None and submission is not None:
            if Grade.objects.filter(submission=submission).exists():
                raise serializers.ValidationError(
                    {'submission_id': 'A grade already exists for this submission.'}
                )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        grade = super().create(validated_data)
        grade.submission.status = Submission.Status.GRADED
        grade.submission.save(update_fields=['status'])
        return grade

    @transaction.atomic
    def update(self, instance, validated_data):
        grade = super().update(instance, validated_data)
        if grade.submission.status != Submission.Status.GRADED:
            grade.submission.status = Submission.Status.GRADED
            grade.submission.save(update_fields=['status'])
        return grade


class QuizAnswerGradeSerializer(serializers.ModelSerializer):
    """Serializer for manually grading or reviewing a QuizAnswer."""

    attempt_id = serializers.UUIDField(source='attempt.attempt_id', read_only=True)
    question_id = serializers.UUIDField(source='question.question_id', read_only=True)
    max_points = serializers.DecimalField(
        source='question.points',
        max_digits=8,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = QuizAnswer
        fields = [
            'answer_id',
            'attempt_id',
            'question_id',
            'max_points',
            'answer_text',
            'file_url',
            'awarded_points',
            'grading_status',
            'graded_by',
            'feedback',
        ]
        read_only_fields = [
            'answer_id',
            'attempt_id',
            'question_id',
            'max_points',
            'answer_text',
            'file_url',
        ]

    def validate(self, attrs):
        awarded = attrs.get('awarded_points')
        if awarded is not None:
            if awarded < Decimal('0.00'):
                raise serializers.ValidationError(
                    {'awarded_points': 'Awarded points cannot be negative.'}
                )
            if awarded > self.instance.question.points:
                raise serializers.ValidationError(
                    {
                        'awarded_points': (
                            f'Awarded points ({awarded}) cannot exceed question points '
                            f'({self.instance.question.points}).'
                        )
                    }
                )
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        if 'grading_status' not in validated_data and 'awarded_points' in validated_data:
            validated_data['grading_status'] = QuizAnswer.GradingStatus.MANUALLY_GRADED
        answer = super().update(instance, validated_data)
        recalculate_attempt_score(answer.attempt)
        return answer
