from django.core.exceptions import ValidationError

from .models import (
    Category,
    Course,
    CourseCoordinator,
    CoursePrerequisite,
    CourseRequest,
    Lesson,
    LessonResource,
    LiveSession,
    Module,
)


def _update(instance, allowed_fields, fields):
    invalid_fields = fields.keys() - set(allowed_fields)
    if invalid_fields:
        raise ValidationError(
            {field: "This field cannot be updated." for field in sorted(invalid_fields)}
        )

    for field, value in fields.items():
        setattr(instance, field, value)
    instance.full_clean()
    if fields:
        instance.save(update_fields=fields.keys())
    return instance


def create_category(*, name):
    instance = Category(
        name=name,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_categories():
    return Category.objects.order_by('name')


def get_category(*, category_id):
    return Category.objects.get(pk=category_id)


def update_category(*, category_id, **fields):
    instance = get_category(category_id=category_id)
    return _update(instance, ('name',), fields)


def delete_category(*, category_id):
    get_category(category_id=category_id).delete()


def create_course(*, category, instructor, code, title, description, price, type):
    instance = Course(
        category=category,
        instructor=instructor,
        code=code,
        title=title,
        description=description,
        price=price,
        type=type,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_courses():
    return Course.objects.order_by('title', 'pk')


def get_course(*, course_id):
    return Course.objects.get(pk=course_id)


def update_course(*, course_id, **fields):
    instance = get_course(course_id=course_id)
    return _update(instance, ('category', 'instructor', 'code', 'title', 'description', 'price', 'type'), fields)


def delete_course(*, course_id):
    get_course(course_id=course_id).delete()


def create_prerequisite(*, course, required_course):
    instance = CoursePrerequisite(
        course=course,
        required_course=required_course,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_prerequisites():
    return CoursePrerequisite.objects.order_by('pk')


def get_prerequisite(*, prerequisite_id):
    return CoursePrerequisite.objects.get(pk=prerequisite_id)


def update_prerequisite(*, prerequisite_id, **fields):
    instance = get_prerequisite(prerequisite_id=prerequisite_id)
    return _update(instance, ('course', 'required_course'), fields)


def delete_prerequisite(*, prerequisite_id):
    get_prerequisite(prerequisite_id=prerequisite_id).delete()


def create_module(*, course, title, position, is_published=False):
    instance = Module(
        course=course,
        title=title,
        position=position,
        is_published=is_published,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_modules():
    return Module.objects.order_by('course_id', 'position', 'pk')


def get_module(*, module_id):
    return Module.objects.get(pk=module_id)


def update_module(*, module_id, **fields):
    instance = get_module(module_id=module_id)
    return _update(instance, ('course', 'title', 'position', 'is_published'), fields)


def delete_module(*, module_id):
    get_module(module_id=module_id).delete()


def create_lesson(*, module, title, position, is_preview=False, type=Lesson.Type.ONLINE):
    instance = Lesson(
        module=module,
        title=title,
        position=position,
        is_preview=is_preview,
        type=type,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_lessons():
    return Lesson.objects.order_by('module_id', 'position', 'pk')


def get_lesson(*, lesson_id):
    return Lesson.objects.get(pk=lesson_id)


def update_lesson(*, lesson_id, **fields):
    instance = get_lesson(lesson_id=lesson_id)
    return _update(instance, ('module', 'title', 'position', 'is_preview', 'type'), fields)


def delete_lesson(*, lesson_id):
    get_lesson(lesson_id=lesson_id).delete()


def create_lesson_resource(*, lesson, storage_key, media_type):
    instance = LessonResource(
        lesson=lesson,
        storage_key=storage_key,
        media_type=media_type,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_lesson_resources():
    return LessonResource.objects.order_by('pk')


def get_lesson_resource(*, lesson_resource_id):
    return LessonResource.objects.get(pk=lesson_resource_id)


def update_lesson_resource(*, lesson_resource_id, **fields):
    instance = get_lesson_resource(lesson_resource_id=lesson_resource_id)
    return _update(instance, ('lesson', 'storage_key', 'media_type'), fields)


def delete_lesson_resource(*, lesson_resource_id):
    get_lesson_resource(lesson_resource_id=lesson_resource_id).delete()


def create_live_session(*, course, instructor, meeting_url, starts_at):
    instance = LiveSession(
        course=course,
        instructor=instructor,
        meeting_url=meeting_url,
        starts_at=starts_at,
    )
    instance.full_clean()
    instance.save()
    return instance


def list_live_sessions():
    return LiveSession.objects.order_by('starts_at', 'pk')


def get_live_session(*, live_session_id):
    return LiveSession.objects.get(pk=live_session_id)


def update_live_session(*, live_session_id, **fields):
    instance = get_live_session(live_session_id=live_session_id)
    return _update(instance, ('course', 'instructor', 'meeting_url', 'starts_at'), fields)


def delete_live_session(*, live_session_id):
    get_live_session(live_session_id=live_session_id).delete()

#create
def create_course_coordinator(*, course, user, status):
    instance = CourseCoordinator(
        course=course,
        user=user,
        status=status,
    )
    instance.full_clean()
    instance.save()
    return instance

def create_course_request(
    *,
    instructor,
    proposed_title,
    description,
    status,
    reviewed_by=None,
    reviewed_at=None,
):
    instance = CourseRequest(
        instructor=instructor,
        reviewed_by=reviewed_by,
        proposed_title=proposed_title,
        description=description,
        status=status,
        reviewed_at=reviewed_at,
    )
    instance.full_clean()
    instance.save()
    return instance


#read
def list_course_coordinators():
    return CourseCoordinator.objects.order_by('assigned_at', 'pk')

def get_course_coordinator(*, assignment_id):
    return CourseCoordinator.objects.get(pk=assignment_id)

def list_course_requests():
    return CourseRequest.objects.order_by('requested_at', 'pk')

def get_course_request(*, request_id):
    return CourseRequest.objects.get(pk=request_id)


#update
def update_course_coordinator(*, assignment_id, **fields):
    instance = get_course_coordinator(assignment_id=assignment_id)
    return _update(instance, ('course', 'user', 'status'), fields)

def update_course_request(*, request_id, **fields):
    instance = get_course_request(request_id=request_id)
    return _update(
        instance,
        ('instructor', 'reviewed_by', 'proposed_title', 'description', 'status', 'reviewed_at'),
        fields,
    )

#delte
def delete_course_coordinator(*, assignment_id):
    get_course_coordinator(assignment_id=assignment_id).delete()

def delete_course_request(*, request_id):
    get_course_request(request_id=request_id).delete()
