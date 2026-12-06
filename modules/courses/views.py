from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAdminUser

from .models import Course
from .serializers import CourseCreateSerializer, CourseSerializer


class CourseListView(ListCreateAPIView):
    queryset = Course.objects.filter(
        status=Course.Status.PUBLISHED
    ).order_by("title")
    serializer_class = CourseSerializer

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CourseCreateSerializer
        return super().get_serializer_class()

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUser()]
        return super().get_permissions()


class CourseDetailView(RetrieveUpdateDestroyAPIView):
    lookup_field = "course_id"

    def get_queryset(self):
        if getattr(self.request.user, "is_staff", False):
            return Course.objects.all()
        return Course.objects.filter(status=Course.Status.PUBLISHED)

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return CourseCreateSerializer
        return CourseSerializer

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAdminUser()]
        return super().get_permissions()