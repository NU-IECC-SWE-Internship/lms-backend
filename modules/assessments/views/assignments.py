from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from ..models import Assignment, Submission
from ..serializers import AssignmentSerializer, SubmissionSerializer


class AssignmentViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for lesson assignments."""

    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer
    lookup_field = 'assignment_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        lesson_id = self.request.query_params.get('lesson_id')
        if lesson_id:
            queryset = queryset.filter(lesson_id=lesson_id)
        return queryset

    @action(detail=True, methods=['get'], url_path='submissions')
    def submissions(self, request, assignment_id=None):
        """List all submissions for a specific assignment."""
        assignment = self.get_object()
        queryset = assignment.submissions.all()
        enrollment_id = request.query_params.get('enrollment_id')
        if enrollment_id:
            queryset = queryset.filter(enrollment_id=enrollment_id)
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
        assignment_id = self.request.query_params.get('assignment_id')
        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)
        enrollment_id = self.request.query_params.get('enrollment_id')
        if enrollment_id:
            queryset = queryset.filter(enrollment_id=enrollment_id)
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset
