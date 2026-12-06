from django.utils import timezone
from rest_framework import serializers

from ..models import Assignment, Submission


class AssignmentSerializer(serializers.ModelSerializer):
    """Serializer for Assignment CRUD operations."""

    files_url = serializers.ListField(
        child=serializers.CharField(max_length=500, allow_blank=False),
        required=False,
        default=list,
    )

    class Meta:
        model = Assignment
        fields = [
            'assignment_id',
            'lesson_id',
            'title',
            'instructions',
            'files_url',
            'max_score',
            'due_at',
            'allow_late_submission',
            'late_penalty_percent',
        ]
        read_only_fields = ['assignment_id']


class SubmissionSerializer(serializers.ModelSerializer):
    """Serializer for Submission CRUD operations."""

    assignment_id = serializers.PrimaryKeyRelatedField(
        source='assignment',
        queryset=Assignment.objects.all(),
    )

    class Meta:
        model = Submission
        fields = [
            'submission_id',
            'assignment_id',
            'enrollment_id',
            'file_url',
            'answer_text',
            'submitted_at',
            'status',
        ]
        read_only_fields = ['submission_id', 'submitted_at']

    def validate(self, attrs):
        instance = self.instance
        assignment = attrs.get('assignment', instance.assignment if instance else None)
        enrollment_id = attrs.get('enrollment_id', instance.enrollment_id if instance else None)
        status = attrs.get('status', instance.status if instance else Submission.Status.SUBMITTED)
        file_url = attrs.get('file_url', instance.file_url if instance else '')
        answer_text = attrs.get('answer_text', instance.answer_text if instance else '')

        if assignment is not None and enrollment_id is not None:
            duplicate_qs = Submission.objects.filter(
                assignment=assignment,
                enrollment_id=enrollment_id,
            )
            if instance is not None:
                duplicate_qs = duplicate_qs.exclude(pk=instance.pk)
            if duplicate_qs.exists():
                raise serializers.ValidationError(
                    {'enrollment_id': 'A submission already exists for this assignment and enrollment.'}
                )

        if status != Submission.Status.DRAFT and not (file_url.strip() or answer_text.strip()):
            raise serializers.ValidationError(
                'Either file_url or answer_text must be provided when submitting.'
            )

        is_submitting_now = (
            instance is None and status != Submission.Status.DRAFT
        ) or (
            instance is not None
            and instance.status == Submission.Status.DRAFT
            and status != Submission.Status.DRAFT
        )
        if (
            is_submitting_now
            and assignment is not None
            and assignment.due_at is not None
            and timezone.now() > assignment.due_at
            and not assignment.allow_late_submission
        ):
            raise serializers.ValidationError(
                {'assignment_id': 'Late submissions are not allowed for this assignment.'}
            )
        return attrs

    def _apply_submission_timing(self, validated_data, assignment, current_status, already_submitted):
        if current_status == Submission.Status.DRAFT:
            return
        now = timezone.now()
        if not already_submitted:
            validated_data['submitted_at'] = now
        if (
            current_status == Submission.Status.SUBMITTED
            and assignment.due_at is not None
            and now > assignment.due_at
        ):
            validated_data['status'] = Submission.Status.LATE

    def create(self, validated_data):
        assignment = validated_data['assignment']
        status = validated_data.get('status', Submission.Status.SUBMITTED)
        self._apply_submission_timing(validated_data, assignment, status, already_submitted=False)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        assignment = validated_data.get('assignment', instance.assignment)
        status = validated_data.get('status', instance.status)
        already_submitted = instance.submitted_at is not None
        self._apply_submission_timing(validated_data, assignment, status, already_submitted=already_submitted)
        return super().update(instance, validated_data)
