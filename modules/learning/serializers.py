from django.utils import timezone
from rest_framework import serializers

from .models import Enrollment


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = (
            "enrollment_id",
            "student",
            "course",
            "status",
            "enrolled_at",
            "completed_at",
        )
        read_only_fields = (
            "enrollment_id",
            "status",
            "enrolled_at",
            "completed_at",
        )


class EnrollmentUpdateSerializer(EnrollmentSerializer):
    class Meta(EnrollmentSerializer.Meta):
        read_only_fields = (
            "enrollment_id",
            "student",
            "course",
            "enrolled_at",
            "completed_at",
        )

    def update(self, instance, validated_data):
        status = validated_data.get("status", instance.status)

        if status == Enrollment.Status.COMPLETED:
            validated_data["completed_at"] = instance.completed_at or timezone.now()
        else:
            validated_data["completed_at"] = None

        return super().update(instance, validated_data)