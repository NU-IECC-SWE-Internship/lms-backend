from rest_framework import mixins, viewsets

from ..models import QuizAnswer, Submission
from ..serializers import QuizAnswerGradeSerializer, SubmissionGradeSerializer


class SubmissionGradingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """Endpoints for reviewing and grading assignment submissions."""

    queryset = Submission.objects.select_related('assignment', 'enrollment').all()
    serializer_class = SubmissionGradeSerializer
    lookup_field = 'submission_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        assignment_id = self.request.query_params.get('assignment_id')
        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)
        enrollment_id = self.request.query_params.get('enrollment_id')
        if enrollment_id:
            queryset = queryset.filter(enrollment_id=enrollment_id)
        graded_by = self.request.query_params.get('graded_by')
        if graded_by:
            queryset = queryset.filter(graded_by=graded_by)
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset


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
