from django.db import transaction
from rest_framework import mixins, viewsets

from modules.common.utils import filter_by_uuid_param

from ..models import Grade, QuizAnswer, Submission
from ..serializers import GradeSerializer, QuizAnswerGradeSerializer


class GradeViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for assignment submission grades."""

    queryset = Grade.objects.select_related('submission', 'submission__assignment').all()
    serializer_class = GradeSerializer
    lookup_field = 'grade_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = filter_by_uuid_param(queryset, self.request, 'submission_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'graded_by')
        queryset = filter_by_uuid_param(
            queryset,
            self.request,
            'assignment_id',
            lookup='submission__assignment_id',
        )
        queryset = filter_by_uuid_param(
            queryset,
            self.request,
            'enrollment_id',
            lookup='submission__enrollment_id',
        )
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
        queryset = filter_by_uuid_param(queryset, self.request, 'attempt_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'quiz_id', lookup='attempt__quiz_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'graded_by')
        grading_status = self.request.query_params.get('grading_status')
        if grading_status:
            queryset = queryset.filter(grading_status=grading_status)
        return queryset
