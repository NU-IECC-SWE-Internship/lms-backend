from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from ..models import QuizAnswer, Submission
from ..services import recalculate_attempt_score


class SubmissionGradeSerializer(serializers.ModelSerializer):
    """Serializer for grading or reviewing an assignment Submission."""

    assignment_id = serializers.UUIDField(source='assignment.assignment_id', read_only=True)
    enrollment_id = serializers.UUIDField(source='enrollment.enrollment_id', read_only=True)
    max_score = serializers.DecimalField(
        source='assignment.max_score',
        max_digits=8,
        decimal_places=2,
        read_only=True,
    )

    class Meta:
        model = Submission
        fields = [
            'submission_id',
            'assignment_id',
            'enrollment_id',
            'max_score',
            'file_url',
            'answer_text',
            'submitted_at',
            'status',
            'score',
            'graded_by',
            'feedback',
            'graded_at',
        ]
        read_only_fields = [
            'submission_id',
            'assignment_id',
            'enrollment_id',
            'max_score',
            'file_url',
            'answer_text',
            'submitted_at',
            'graded_at',
        ]

    def validate(self, attrs):
        score = attrs.get('score')
        if score is not None:
            if score < Decimal('0.00'):
                raise serializers.ValidationError({'score': 'Score cannot be negative.'})
            if score > self.instance.assignment.max_score:
                raise serializers.ValidationError(
                    {
                        'score': (
                            f'Score ({score}) cannot exceed assignment max_score '
                            f'({self.instance.assignment.max_score}).'
                        )
                    }
                )
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        if 'score' in validated_data:
            if validated_data['score'] is not None:
                validated_data['graded_at'] = timezone.now()
                if 'status' not in validated_data:
                    validated_data['status'] = Submission.Status.GRADED
            else:
                validated_data['graded_at'] = None
                if 'status' not in validated_data:
                    due_at = instance.assignment.due_at
                    is_late = (
                        due_at is not None
                        and instance.submitted_at is not None
                        and instance.submitted_at > due_at
                    )
                    validated_data['status'] = (
                        Submission.Status.LATE if is_late else Submission.Status.SUBMITTED
                    )
        return super().update(instance, validated_data)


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
        if (
            'grading_status' not in validated_data
            and 'awarded_points' in validated_data
            and validated_data['awarded_points'] is not None
        ):
            validated_data['grading_status'] = QuizAnswer.GradingStatus.MANUALLY_GRADED
        answer = super().update(instance, validated_data)
        recalculate_attempt_score(answer.attempt)
        return answer
