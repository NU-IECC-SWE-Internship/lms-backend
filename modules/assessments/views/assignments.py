from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from modules.common.utils import filter_by_uuid_param

from ..models import Assignment, Submission
from ..serializers import AssignmentSerializer, SubmissionSerializer


class AssignmentViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for lesson assignments."""

    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer
    lookup_field = 'assignment_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        return filter_by_uuid_param(queryset, self.request, 'lesson_id')

    @action(detail=True, methods=['get'], url_path='submissions')
    def submissions(self, request, assignment_id=None):
        """List all submissions for a specific assignment."""
        assignment = self.get_object()
        queryset = assignment.submissions.all()
        queryset = filter_by_uuid_param(queryset, request, 'enrollment_id')
        status_param = request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        serializer = SubmissionSerializer(queryset, many=True)
        return Response(serializer.data)


class SubmissionViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for assignment submissions."""

    queryset = Submission.objects.select_related('assignment').all()
    serializer_class = SubmissionSerializer
    lookup_field = 'submission_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = filter_by_uuid_param(queryset, self.request, 'assignment_id', lookup='assignment_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'enrollment_id')
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset
