from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    CategoryViewSet,
    CourseDetailView,
    CourseListView,
    CoursePrerequisiteViewSet,
    LessonResourceViewSet,
    LessonViewSet,
    LiveSessionViewSet,
    ModuleViewSet,
)

router = SimpleRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("prerequisites", CoursePrerequisiteViewSet, basename="prerequisite")
router.register("modules", ModuleViewSet, basename="module")
router.register("lessons", LessonViewSet, basename="lesson")
router.register("lesson-resources", LessonResourceViewSet, basename="lesson-resource")
router.register("live-sessions", LiveSessionViewSet, basename="live-session")

urlpatterns = [
    path("", CourseListView.as_view(), name="course-list"),
    path("<uuid:course_id>/", CourseDetailView.as_view(), name="course-detail"),
    path("", include(router.urls)),
]