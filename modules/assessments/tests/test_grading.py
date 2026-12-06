from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from ..models import Assignment, Grade, Question, Quiz, QuizAnswer, QuizAttempt, Submission
from .helpers import create_assessment_context


class GradingModuleTests(APITestCase):
    def setUp(self):
        ctx = create_assessment_context('grade')
        self.lesson = ctx['lesson']
        self.enrollment = ctx['enrollment']
        self.instructor_id = ctx['instructor_user'].user_id

    def test_assignment_grade_crud_and_submission_status_sync(self):
        assignment = Assignment.objects.create(
            lesson=self.lesson,
            title='Lab 1',
            max_score=Decimal('50.00'),
        )
        submission = Submission.objects.create(
            assignment=assignment,
            enrollment=self.enrollment,
            answer_text='Completed lab.',
        )

        # Exceeding max_score should fail
        over_res = self.client.post(
            '/api/grades/',
            {
                'submission_id': str(submission.submission_id),
                'graded_by': str(self.instructor_id),
                'score': '60.00',
            },
            format='json',
        )
        self.assertEqual(over_res.status_code, status.HTTP_400_BAD_REQUEST)

        create_res = self.client.post(
            '/api/grades/',
            {
                'submission_id': str(submission.submission_id),
                'graded_by': str(self.instructor_id),
                'score': '45.00',
                'feedback': 'Well done!',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        grade_id = create_res.data['grade_id']

        submission.refresh_from_db()
        self.assertEqual(submission.status, Submission.Status.GRADED)

        # Duplicate grade for same submission should fail
        dup_res = self.client.post(
            '/api/grades/',
            {
                'submission_id': str(submission.submission_id),
                'graded_by': str(self.instructor_id),
                'score': '40.00',
            },
            format='json',
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        patch_res = self.client.patch(
            f'/api/grades/{grade_id}/',
            {'score': '48.50'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(patch_res.data['score']), Decimal('48.50'))

        del_res = self.client.delete(f'/api/grades/{grade_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Grade.objects.filter(pk=grade_id).exists())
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
