from rest_framework import serializers

from .models import Course


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ("course_id", "code", "title", "price", "type")
class CourseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = (
            "course_id",
            "category",
            "instructor",
            "code",
            "title",
            "description",
            "price",
            "type",
        )
        read_only_fields = ("course_id",)