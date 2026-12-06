from django.db import transaction
from rest_framework import mixins, viewsets

from ..models import Grade, QuizAnswer, Submission
from ..serializers import GradeSerializer, QuizAnswerGradeSerializer


class GradeViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for assignment submission grades."""

    queryset = Grade.objects.select_related('submission', 'submission__assignment').all()
    serializer_class = GradeSerializer
    lookup_field = 'grade_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        submission_id = self.request.query_params.get('submission_id')
        if submission_id:
            queryset = queryset.filter(submission_id=submission_id)
        graded_by = self.request.query_params.get('graded_by')
        if graded_by:
            queryset = queryset.filter(graded_by=graded_by)
        assignment_id = self.request.query_params.get('assignment_id')
        if assignment_id:
            queryset = queryset.filter(submission__assignment_id=assignment_id)
        enrollment_id = self.request.query_params.get('enrollment_id')
        if enrollment_id:
            queryset = queryset.filter(submission__enrollment_id=enrollment_id)
        return queryset

    @transaction.atomic
    def perform_destroy(self, instance):
        submission = instance.submission
        due_at = submission.assignment.due_at
        is_late = (
            due_at is not None
            and submission.submitted_at is not None
            and submission.submitted_at > due_at
        )
        instance.delete()
        submission.status = Submission.Status.LATE if is_late else Submission.Status.SUBMITTED
        submission.save(update_fields=['status'])


class QuizAnswerGradingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Endpoints for reviewing and manually grading quiz answers."""

    queryset = QuizAnswer.objects.select_related('attempt', 'question').all()
    serializer_class = QuizAnswerGradeSerializer
    lookup_field = 'answer_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        attempt_id = self.request.query_params.get('attempt_id')
        if attempt_id:
            queryset = queryset.filter(attempt_id=attempt_id)
        quiz_id = self.request.query_params.get('quiz_id')
        if quiz_id:
            queryset = queryset.filter(attempt__quiz_id=quiz_id)
        graded_by = self.request.query_params.get('graded_by')
        if graded_by:
            queryset = queryset.filter(graded_by=graded_by)
        grading_status = self.request.query_params.get('grading_status')
        if grading_status:
            queryset = queryset.filter(grading_status=grading_status)
        return queryset
