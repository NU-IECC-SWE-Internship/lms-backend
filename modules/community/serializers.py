from rest_framework import serializers

from .models import CourseReview


class CourseReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseReview
        fields = ("review_id", "enrollment", "rating", "comment", "created_at")
        read_only_fields = ("review_id", "created_at")

    def validate_enrollment(self, enrollment):
        if self.instance is not None and enrollment.pk != self.instance.enrollment_id:
            raise serializers.ValidationError(
                "The enrollment cannot be changed after creating the review."
            )
        return enrollment