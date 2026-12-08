import uuid

from django.db import models


class Category(models.Model):
    category_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Course(models.Model):
    class Type(models.TextChoices):
        ONLINE = "ONLINE", "Online"
        RECORDED = "RECORDED", "Recorded"
        HYBRID = "HYBRID", "Hybrid"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    course_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="courses",
    )
    instructor = models.ForeignKey(
        "accounts.Instructor",
        on_delete=models.PROTECT,
        related_name="courses",
    )
    code = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    published_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.title


class CoursePrerequisite(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="prerequisite_links",
    )
    required_course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="required_for_links",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "required_course"],
                name="unique_course_prerequisite",
            ),
            models.CheckConstraint(
                condition=~models.Q(course=models.F("required_course")),
                name="course_cannot_require_itself",
            ),
        ]


class Module(models.Model):
    module_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="modules",
    )
    title = models.CharField(max_length=100)
    position = models.PositiveIntegerField()
    is_published = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    class Type(models.TextChoices):
        ONLINE = "ONLINE", "Online"
        RECORDED = "RECORDED", "Recorded"
        HYBRID = "HYBRID", "Hybrid"

    lesson_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="lessons",
    )
    title = models.CharField(max_length=100)
    position = models.PositiveIntegerField()
    is_preview = models.BooleanField(default=False)
    type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.ONLINE,
    )

    def __str__(self):
        return self.title


class LessonResource(models.Model):
    resource_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="resources",
    )
    storage_key = models.CharField(max_length=500)
    media_type = models.CharField(max_length=100)

    def __str__(self):
        return self.storage_key


class LiveSession(models.Model):
    session_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="live_sessions",
    )
    instructor = models.ForeignKey(
        "accounts.Instructor",
        on_delete=models.PROTECT,
        related_name="live_sessions",
    )
    meeting_url = models.URLField(max_length=500)
    starts_at = models.DateTimeField()


class CourseCoordinator(models.Model):
    assignment_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="coordinator_assignments")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="course_coordinator_assignments")
    assigned_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20)


class CourseRequest(models.Model):
    request_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    instructor = models.ForeignKey("accounts.Instructor", on_delete=models.PROTECT, related_name="course_requests")
    reviewed_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_course_requests")
    proposed_title = models.CharField(max_length=100)
    description = models.TextField()
    status = models.CharField(max_length=20)
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)