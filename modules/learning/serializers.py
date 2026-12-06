from django.utils import timezone
from rest_framework import serializers

from .models import Certificate, Enrollment, LessonProgress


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


class LessonProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonProgress
        fields = (
            "id",
            "enrollment",
            "lesson",
            "status",
            "last_position_seconds",
            "completed_at",
        )
        read_only_fields = ("id", "completed_at")
        validators = [
            serializers.UniqueTogetherValidator(
                queryset=LessonProgress.objects.all(),
                fields=("enrollment", "lesson"),
                message="Progress already exists for this enrollment and lesson.",
            ),
        ]

    def validate(self, attrs):
        if self.instance is None:
            enrollment = attrs["enrollment"]
            lesson = attrs["lesson"]
        else:
            enrollment = self.instance.enrollment
            lesson = self.instance.lesson

            if attrs.get("enrollment", enrollment) != enrollment:
                raise serializers.ValidationError(
                    {"enrollment": "The enrollment cannot be changed."}
                )

            if attrs.get("lesson", lesson) != lesson:
                raise serializers.ValidationError(
                    {"lesson": "The lesson cannot be changed."}
                )

        if lesson.module.course_id != enrollment.course_id:
            raise serializers.ValidationError(
                {"lesson": "This lesson does not belong to the enrolled course."}
            )

        return attrs

    def create(self, validated_data):
        if validated_data.get("status") == LessonProgress.Status.COMPLETED:
            validated_data["completed_at"] = timezone.now()

        return super().create(validated_data)

    def update(self, instance, validated_data):
        status = validated_data.get("status", instance.status)

        if status == LessonProgress.Status.COMPLETED:
            validated_data["completed_at"] = instance.completed_at or timezone.now()
        else:
            validated_data["completed_at"] = None

        return super().update(instance, validated_data)


class CertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certificate
        fields = (
            "certificate_id",
            "enrollment",
            "issued_at",
            "verification_code",
        )
        read_only_fields = (
            "certificate_id",
            "issued_at",
            "verification_code",
        )

    def validate_enrollment(self, enrollment):
        if enrollment.status != Enrollment.Status.COMPLETED:
            raise serializers.ValidationError(
                "The enrollment must be completed before issuing a certificate."
            )

        return enrollment