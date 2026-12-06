from django.urls import path

from .views import CourseReviewDetailView, CourseReviewListView

urlpatterns = [
    path("reviews/", CourseReviewListView.as_view(), name="course-review-list"),
    path(
        "reviews/<uuid:review_id>/",
        CourseReviewDetailView.as_view(),
        name="course-review-detail",
    ),
]