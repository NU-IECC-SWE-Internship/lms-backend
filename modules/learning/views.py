from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAdminUser

from .models import Enrollment
from .serializers import EnrollmentSerializer, EnrollmentUpdateSerializer


class EnrollmentListView(ListCreateAPIView):
    queryset = Enrollment.objects.order_by("-enrolled_at")
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAdminUser]


class EnrollmentDetailView(RetrieveUpdateDestroyAPIView):
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAdminUser]
    lookup_field = "enrollment_id"

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return EnrollmentUpdateSerializer
        return super().get_serializer_class()