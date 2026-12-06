from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import SAFE_METHODS, IsAdminUser
from rest_framework.viewsets import ModelViewSet

from .models import (
    Category,
    Course,
    CoursePrerequisite,
    Lesson,
    LessonResource,
    LiveSession,
    Module,
)
from .serializers import (
    CategorySerializer,
    CourseCreateSerializer,
    CoursePrerequisiteSerializer,
    CourseSerializer,
    LessonResourceSerializer,
    LessonSerializer,
    LiveSessionSerializer,
    ModuleSerializer,
)


class CourseListView(ListCreateAPIView):
    queryset = Course.objects.filter(
        status=Course.Status.PUBLISHED,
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
        queryset = Course.objects.all()
        if getattr(self.request.user, "is_staff", False):
            return queryset
        return queryset.filter(status=Course.Status.PUBLISHED)

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return CourseCreateSerializer
        return CourseSerializer

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAdminUser()]
        return super().get_permissions()

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError(
                {"detail": "This course is referenced by protected records."}
            ) from exc


class StaffWriteViewSet(ModelViewSet):
    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return super().get_permissions()
        return [IsAdminUser()]


class CategoryViewSet(StaffWriteViewSet):
    queryset = Category.objects.order_by("name")
    serializer_class = CategorySerializer
    lookup_field = "category_id"

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError(
                {"detail": "This category is assigned to one or more courses."}
            ) from exc


class CoursePrerequisiteViewSet(StaffWriteViewSet):
    serializer_class = CoursePrerequisiteSerializer

    def get_queryset(self):
        queryset = CoursePrerequisite.objects.order_by("pk")
        if getattr(self.request.user, "is_staff", False):
            return queryset
        return queryset.filter(
            course__status=Course.Status.PUBLISHED,
            required_course__status=Course.Status.PUBLISHED,
        )


class ModuleViewSet(StaffWriteViewSet):
    serializer_class = ModuleSerializer
    lookup_field = "module_id"

    def get_queryset(self):
        queryset = Module.objects.order_by("course_id", "position", "module_id")
        if getattr(self.request.user, "is_staff", False):
            return queryset
        return queryset.filter(
            is_published=True,
            course__status=Course.Status.PUBLISHED,
        )


class LessonViewSet(StaffWriteViewSet):
    serializer_class = LessonSerializer
    lookup_field = "lesson_id"

    def get_queryset(self):
        queryset = Lesson.objects.order_by("module_id", "position", "lesson_id")
        if getattr(self.request.user, "is_staff", False):
            return queryset
        return queryset.filter(
            module__is_published=True,
            module__course__status=Course.Status.PUBLISHED,
        )


class LessonResourceViewSet(ModelViewSet):
    queryset = LessonResource.objects.order_by("resource_id")
    serializer_class = LessonResourceSerializer
    lookup_field = "resource_id"
    permission_classes = [IsAdminUser]


class LiveSessionViewSet(ModelViewSet):
    queryset = LiveSession.objects.order_by("starts_at", "session_id")
    serializer_class = LiveSessionSerializer
    lookup_field = "session_id"
    permission_classes = [IsAdminUser]