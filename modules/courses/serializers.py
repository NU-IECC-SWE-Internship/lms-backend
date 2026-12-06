from rest_framework import serializers

from .models import (
    Category,
    Course,
    CoursePrerequisite,
    Lesson,
    LessonResource,
    LiveSession,
    Module,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("category_id", "name")
        read_only_fields = ("category_id",)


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


class CoursePrerequisiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoursePrerequisite
        fields = ("id", "course", "required_course")
        read_only_fields = ("id",)

    def validate(self, attrs):
        course = attrs.get("course")
        required_course = attrs.get("required_course")

        if self.instance is not None:
            course = attrs.get("course", self.instance.course)
            required_course = attrs.get(
                "required_course", self.instance.required_course
            )

        if course == required_course:
            raise serializers.ValidationError(
                {"required_course": "A course cannot require itself."}
            )

        return attrs


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ("module_id", "course", "title", "position", "is_published")
        read_only_fields = ("module_id",)


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ("lesson_id", "module", "title", "position", "is_preview", "type")
        read_only_fields = ("lesson_id",)


class LessonResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonResource
        fields = ("resource_id", "lesson", "storage_key", "media_type")
        read_only_fields = ("resource_id",)


class LiveSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LiveSession
        fields = ("session_id", "course", "instructor", "meeting_url", "starts_at")
        read_only_fields = ("session_id",)