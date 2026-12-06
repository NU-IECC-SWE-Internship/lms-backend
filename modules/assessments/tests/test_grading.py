from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ..models import Assignment, Question, Quiz, QuizAnswer, QuizAttempt, Submission
from .helpers import create_assessment_context


class GradingModuleTests(APITestCase):
    def setUp(self):
        ctx = create_assessment_context('grade')
        self.lesson = ctx['lesson']
        self.enrollment = ctx['enrollment']
        self.instructor_id = ctx['instructor_user'].user_id

    def test_submission_grading_and_status_sync(self):
        assignment = Assignment.objects.create(
            lesson=self.lesson,
            title='Lab 1',
            max_score=Decimal('50.00'),
            due_at=timezone.now() + timedelta(days=1),
        )
        submission = Submission.objects.create(
            assignment=assignment,
            enrollment=self.enrollment,
            answer_text='Completed lab.',
            submitted_at=timezone.now(),
        )

        # Exceeding max_score should fail
        over_res = self.client.patch(
            f'/api/grading/submissions/{submission.submission_id}/',
            {
                'graded_by': str(self.instructor_id),
                'score': '60.00',
            },
            format='json',
        )
        self.assertEqual(over_res.status_code, status.HTTP_400_BAD_REQUEST)

        # POST /api/grading/submissions/ should not be allowed
        post_res = self.client.post(
            '/api/grading/submissions/',
            {
                'submission_id': str(submission.submission_id),
                'score': '40.00',
            },
            format='json',
        )
        self.assertEqual(post_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        grade_res = self.client.patch(
            f'/api/grading/submissions/{submission.submission_id}/',
            {
                'graded_by': str(self.instructor_id),
                'score': '45.00',
                'feedback': 'Well done!',
            },
            format='json',
        )
        self.assertEqual(grade_res.status_code, status.HTTP_200_OK)
        self.assertEqual(grade_res.data['status'], Submission.Status.GRADED)
        self.assertIsNotNone(grade_res.data['graded_at'])

        submission.refresh_from_db()
        self.assertEqual(submission.status, Submission.Status.GRADED)
        self.assertEqual(submission.score, Decimal('45.00'))

        # Students cannot modify or delete a graded submission
        student_patch = self.client.patch(
            f'/api/submissions/{submission.submission_id}/',
            {'answer_text': 'Trying to change after grading'},
            format='json',
        )
        self.assertEqual(student_patch.status_code, status.HTTP_400_BAD_REQUEST)

        student_delete = self.client.delete(f'/api/submissions/{submission.submission_id}/')
        self.assertEqual(student_delete.status_code, status.HTTP_400_BAD_REQUEST)

        # Clearing score resets status back to submitted (or late if past due)
        clear_res = self.client.patch(
            f'/api/grading/submissions/{submission.submission_id}/',
            {
                'score': None,
                'graded_by': None,
                'feedback': '',
            },
            format='json',
        )
        self.assertEqual(clear_res.status_code, status.HTTP_200_OK)
        self.assertIsNone(clear_res.data['graded_at'])
        submission.refresh_from_db()
        self.assertEqual(submission.status, Submission.Status.SUBMITTED)

    def test_manual_quiz_answer_grading_recalculates_attempt_score(self):
        quiz = Quiz.objects.create(
            lesson=self.lesson,
            title='Essay Quiz',
            passing_score=Decimal('5.00'),
        )
        q_essay = Question.objects.create(
            quiz=quiz,
            question_text='Describe REST.',
            question_type=Question.QuestionType.ESSAY,
            points=Decimal('10.00'),
        )
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            enrollment=self.enrollment,
            status=QuizAttempt.Status.SUBMITTED,
            score=Decimal('0.00'),
        )
        answer = QuizAnswer.objects.create(
            attempt=attempt,
            question=q_essay,
            answer_text='Representational State Transfer.',
            grading_status=QuizAnswer.GradingStatus.PENDING,
        )

        # Over-scoring should fail
        bad_res = self.client.patch(
            f'/api/grading/quiz-answers/{answer.answer_id}/',
            {
                'awarded_points': '12.00',
                'graded_by': str(self.instructor_id),
            },
            format='json',
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        grade_res = self.client.patch(
            f'/api/grading/quiz-answers/{answer.answer_id}/',
            {
                'awarded_points': '8.50',
                'graded_by': str(self.instructor_id),
                'feedback': 'Clear summary.',
            },
            format='json',
        )
        self.assertEqual(grade_res.status_code, status.HTTP_200_OK)
        self.assertEqual(
            grade_res.data['grading_status'],
            QuizAnswer.GradingStatus.MANUALLY_GRADED,
        )

        attempt.refresh_from_db()
        self.assertEqual(attempt.score, Decimal('8.50'))
        self.assertEqual(attempt.status, QuizAttempt.Status.GRADED)
