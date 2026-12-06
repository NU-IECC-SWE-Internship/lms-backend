from django.urls import path

from .views import EnrollmentDetailView, EnrollmentListView

urlpatterns = [
    path("enrollments/", EnrollmentListView.as_view(), name="enrollment-list"),
    path(
        "enrollments/<uuid:enrollment_id>/",
        EnrollmentDetailView.as_view(),
        name="enrollment-detail",
    ),
]