from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    CertificateDetailView,
    CertificateListView,
    EnrollmentDetailView,
    EnrollmentListView,
    LessonProgressViewSet,
)

router = SimpleRouter()
router.register("lesson-progress", LessonProgressViewSet, basename="lesson-progress")

urlpatterns = [
    path("enrollments/", EnrollmentListView.as_view(), name="enrollment-list"),
    path(
        "enrollments/<uuid:enrollment_id>/",
        EnrollmentDetailView.as_view(),
        name="enrollment-detail",
    ),
    path("certificates/", CertificateListView.as_view(), name="certificate-list"),
    path(
        "certificates/<uuid:certificate_id>/",
        CertificateDetailView.as_view(),
        name="certificate-detail",
    ),
    path("", include(router.urls)),
]