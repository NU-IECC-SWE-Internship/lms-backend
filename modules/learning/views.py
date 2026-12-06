from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveDestroyAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAdminUser
from rest_framework.viewsets import ModelViewSet

from .models import Certificate, Enrollment, LessonProgress
from .serializers import (
    CertificateSerializer,
    EnrollmentSerializer,
    EnrollmentUpdateSerializer,
    LessonProgressSerializer,
)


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


class LessonProgressViewSet(ModelViewSet):
    queryset = LessonProgress.objects.order_by("pk")
    serializer_class = LessonProgressSerializer
    permission_classes = [IsAdminUser]


class CertificateListView(ListCreateAPIView):
    queryset = Certificate.objects.order_by("-issued_at")
    serializer_class = CertificateSerializer
    permission_classes = [IsAdminUser]


class CertificateDetailView(RetrieveDestroyAPIView):
    queryset = Certificate.objects.all()
    serializer_class = CertificateSerializer
    permission_classes = [IsAdminUser]
    lookup_field = "certificate_id"