import uuid
from decimal import Decimal

from modules.accounts.models import Instructor, Student, User
from modules.courses.models import Category, Course, Lesson, Module
from modules.learning.models import Enrollment


def create_assessment_context(suffix: str | None = None) -> dict:
    """Create a realistic User, Lesson, and Enrollment fixture graph for assessment tests."""
    tag = suffix or uuid.uuid4().hex[:8]
    instructor_user = User.objects.create_user(
        email=f'instructor-{tag}@example.com',
        username=f'inst_{tag}',
        password='StrongPassword123!',
        first_name='Ada',
        last_name='Lovelace',
        role=User.Role.INSTRUCTOR,
    )
    instructor = Instructor.objects.create(user=instructor_user)

    student_user = User.objects.create_user(
        email=f'student-{tag}@example.com',
        username=f'stud_{tag}',
        password='StrongPassword123!',
        first_name='Grace',
        last_name='Hopper',
        role=User.Role.STUDENT,
    )
    student = Student.objects.create(user=student_user)

    category = Category.objects.create(name=f'CS-{tag}')
    course = Course.objects.create(
        category=category,
        instructor=instructor,
        code=f'CS101-{tag}',
        title=f'Intro to CS {tag}',
        description='Course description',
        price=Decimal('49.99'),
        type=Course.Type.RECORDED,
    )
    module = Module.objects.create(course=course, title='Module 1', position=1)
    lesson = Lesson.objects.create(module=module, title='Lesson 1', position=1)
    other_lesson = Lesson.objects.create(module=module, title='Lesson 2', position=2)
    enrollment = Enrollment.objects.create(student=student, course=course)

    return {
        'instructor_user': instructor_user,
        'student_user': student_user,
        'course': course,
        'lesson': lesson,
        'other_lesson': other_lesson,
        'enrollment': enrollment,
    }
