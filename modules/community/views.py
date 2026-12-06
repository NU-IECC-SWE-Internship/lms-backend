from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAdminUser

from .models import CourseReview
from .serializers import CourseReviewSerializer


class CourseReviewListView(ListCreateAPIView):
    queryset = CourseReview.objects.order_by("-created_at")
    serializer_class = CourseReviewSerializer
    permission_classes = [IsAdminUser]


class CourseReviewDetailView(RetrieveUpdateDestroyAPIView):
    queryset = CourseReview.objects.all()
    serializer_class = CourseReviewSerializer
    permission_classes = [IsAdminUser]
    lookup_field = "review_id"