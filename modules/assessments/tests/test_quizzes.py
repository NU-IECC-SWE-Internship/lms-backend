from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ..models import (
    AcceptedAnswer,
    Question,
    QuestionOption,
    Quiz,
    QuizAnswer,
    QuizAttempt,
)
from .helpers import create_assessment_context


class QuizModuleCRUDAndGradingTests(APITestCase):
    def setUp(self):
        ctx = create_assessment_context('quiz')
        self.lesson = ctx['lesson']
        self.enrollment = ctx['enrollment']
        self.lesson_id = self.lesson.lesson_id
        self.enrollment_id = self.enrollment.enrollment_id

    def test_quiz_question_option_and_accepted_answer_cruds(self):
        quiz_res = self.client.post(
            '/api/quizzes/',
            {
                'lesson_id': str(self.lesson_id),
                'title': 'Python Basics',
                'time_limit_minutes': 30,
                'max_attempts': 2,
                'passing_score': '5.00',
            },
            format='json',
        )
        self.assertEqual(quiz_res.status_code, status.HTTP_201_CREATED)
        quiz_id = quiz_res.data['quiz_id']

        q_res = self.client.post(
            '/api/questions/',
            {
                'quiz_id': quiz_id,
                'question_text': 'Which keyword defines a function?',
                'question_type': Question.QuestionType.MULTIPLE_CHOICE,
                'points': '2.00',
                'position': 1,
                'options': [
                    {'option_text': 'def', 'is_correct': True, 'position': 1},
                    {'option_text': 'func', 'is_correct': False, 'position': 2},
                ],
            },
            format='json',
        )
        self.assertEqual(q_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(q_res.data['options']), 2)
        question_id = q_res.data['question_id']

        patch_q_res = self.client.patch(
            f'/api/questions/{question_id}/',
            {
                'options': [
                    {'option_text': 'def', 'is_correct': True, 'position': 1},
                    {'option_text': 'func', 'is_correct': False, 'position': 2},
                    {'option_text': 'lambda', 'is_correct': False, 'position': 3},
                ]
            },
            format='json',
        )
        self.assertEqual(patch_q_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(patch_q_res.data['options']), 3)

        short_res = self.client.post(
            '/api/questions/',
            {
                'quiz_id': quiz_id,
                'question_text': 'What is the package manager for Python?',
                'question_type': Question.QuestionType.SHORT_ANSWER,
                'points': '1.00',
                'position': 2,
                'accepted_answers': [
                    {'answer_value': 'pip', 'match_mode': AcceptedAnswer.MatchMode.EXACT},
                ],
            },
            format='json',
        )
        self.assertEqual(short_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(short_res.data['accepted_answers']), 1)

        list_q_res = self.client.get(f'/api/questions/?quiz_id={quiz_id}')
        self.assertEqual(list_q_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_q_res.data), 2)

    def test_attempt_max_attempts_and_submit_auto_grading(self):
        quiz = Quiz.objects.create(
            lesson=self.lesson,
            title='Mixed Auto & Manual Quiz',
            max_attempts=1,
            passing_score=Decimal('5.00'),
        )

        # 1. Multiple Choice (2 pts)
        q_mcq = Question.objects.create(
            quiz=quiz,
            question_text='2 + 2 = ?',
            question_type=Question.QuestionType.MULTIPLE_CHOICE,
            points=Decimal('2.00'),
            position=1,
        )
        mcq_correct = QuestionOption.objects.create(
            question=q_mcq, option_text='4', is_correct=True, position=1
        )
        QuestionOption.objects.create(
            question=q_mcq, option_text='5', is_correct=False, position=2
        )

        # 2. True / False (2 pts)
        q_tf = Question.objects.create(
            quiz=quiz,
            question_text='Python is dynamically typed.',
            question_type=Question.QuestionType.TRUE_FALSE,
            points=Decimal('2.00'),
            position=2,
        )
        tf_true = QuestionOption.objects.create(
            question=q_tf, option_text='True', is_correct=True, position=1
        )
        QuestionOption.objects.create(
            question=q_tf, option_text='False', is_correct=False, position=2
        )

        # 3. Numeric with tolerance (2 pts)
        q_num = Question.objects.create(
            quiz=quiz,
            question_text='Value of pi (2 decimals)?',
            question_type=Question.QuestionType.NUMERIC,
            points=Decimal('2.00'),
            numeric_tolerance=Decimal('0.02'),
            position=3,
        )
        AcceptedAnswer.objects.create(
            question=q_num,
            answer_value='3.14',
            match_mode=AcceptedAnswer.MatchMode.NUMERIC,
        )

        # 4. Essay (4 pts, manual grading)
        q_essay = Question.objects.create(
            quiz=quiz,
            question_text='Explain polymorphism.',
            question_type=Question.QuestionType.ESSAY,
            points=Decimal('4.00'),
            position=4,
        )

        start_res = self.client.post(
            '/api/quiz-attempts/',
            {
                'quiz_id': str(quiz.quiz_id),
                'enrollment_id': str(self.enrollment_id),
            },
            format='json',
        )
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data['attempt_id']

        # Second attempt should be blocked by max_attempts=1
        blocked_res = self.client.post(
            '/api/quiz-attempts/',
            {
                'quiz_id': str(quiz.quiz_id),
                'enrollment_id': str(self.enrollment_id),
            },
            format='json',
        )
        self.assertEqual(blocked_res.status_code, status.HTTP_400_BAD_REQUEST)

        submit_res = self.client.post(
            f'/api/quiz-attempts/{attempt_id}/submit/',
            {
                'answers': [
                    {
                        'question_id': str(q_mcq.question_id),
                        'selected_options': [str(mcq_correct.option_id)],
                    },
                    {
                        'question_id': str(q_tf.question_id),
                        'selected_options': [str(tf_true.option_id)],
                    },
                    {
                        'question_id': str(q_num.question_id),
                        'answer_text': '3.15',
                    },
                    {
                        'question_id': str(q_essay.question_id),
                        'answer_text': 'Objects sharing an interface.',
                    },
                ]
            },
            format='json',
        )
        self.assertEqual(submit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(submit_res.data['score']), Decimal('6.00'))
        self.assertEqual(submit_res.data['status'], QuizAttempt.Status.SUBMITTED)

        essay_answer = QuizAnswer.objects.get(attempt_id=attempt_id, question=q_essay)
        self.assertEqual(essay_answer.grading_status, QuizAnswer.GradingStatus.PENDING)

    def test_multi_select_short_answer_and_health_check(self):
        health = self.client.get('/api/health/')
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertEqual(health.data, {'status': 'ok'})

        quiz = Quiz.objects.create(
            lesson=self.lesson,
            title='Advanced Quiz',
            passing_score=Decimal('3.00'),
        )
        q_multi = Question.objects.create(
            quiz=quiz,
            question_text='Select prime numbers.',
            question_type=Question.QuestionType.MULTI_SELECT,
            points=Decimal('2.00'),
            position=1,
        )
        p2 = QuestionOption.objects.create(question=q_multi, option_text='2', is_correct=True, position=1)
        p3 = QuestionOption.objects.create(question=q_multi, option_text='3', is_correct=True, position=2)
        QuestionOption.objects.create(question=q_multi, option_text='4', is_correct=False, position=3)

        q_short = Question.objects.create(
            quiz=quiz,
            question_text='What protocol secures HTTP?',
            question_type=Question.QuestionType.SHORT_ANSWER,
            points=Decimal('1.00'),
            is_case_sensitive=False,
            position=2,
        )
        AcceptedAnswer.objects.create(
            question=q_short,
            answer_value='tls',
            match_mode=AcceptedAnswer.MatchMode.CONTAINS,
        )

        attempt = QuizAttempt.objects.create(quiz=quiz, enrollment=self.enrollment)
        submit_res = self.client.post(
            f'/api/quiz-attempts/{attempt.attempt_id}/submit/',
            {
                'answers': [
                    {
                        'question_id': str(q_multi.question_id),
                        'selected_options': [
                            str(p2.option_id),
                            str(p3.option_id),
                        ],
                    },
                    {
                        'question_id': str(q_short.question_id),
                        'answer_text': 'TLS 1.3',
                    },
                ]
            },
            format='json',
        )
        self.assertEqual(submit_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(submit_res.data['score']), Decimal('3.00'))
        self.assertEqual(submit_res.data['status'], QuizAttempt.Status.GRADED)

        # Selecting an option from a different question should fail validation
        other_q = Question.objects.create(
            quiz=quiz,
            question_text='Another question',
            question_type=Question.QuestionType.TRUE_FALSE,
            points=Decimal('1.00'),
            position=3,
        )
        other_opt = QuestionOption.objects.create(
            question=other_q, option_text='True', is_correct=True, position=1
        )
        other_attempt = QuizAttempt.objects.create(quiz=quiz, enrollment=self.enrollment)
        bad_answer = self.client.post(
            '/api/quiz-answers/',
            {
                'attempt_id': str(other_attempt.attempt_id),
                'question_id': str(q_multi.question_id),
                'selected_options': [str(other_opt.option_id)],
            },
            format='json',
        )
        self.assertEqual(bad_answer.status_code, status.HTTP_400_BAD_REQUEST)

    def test_read_only_grade_fields_and_time_limit_expiration(self):
        quiz = Quiz.objects.create(
            lesson=self.lesson,
            title='Timed Quiz',
            time_limit_minutes=15,
            passing_score=Decimal('1.00'),
        )
        question = Question.objects.create(
            quiz=quiz,
            question_text='Capital of France?',
            question_type=Question.QuestionType.SHORT_ANSWER,
            points=Decimal('5.00'),
            position=1,
        )

        # Attempting to self-set score/status on attempt creation is ignored
        attempt_res = self.client.post(
            '/api/quiz-attempts/',
            {
                'quiz_id': str(quiz.quiz_id),
                'enrollment_id': str(self.enrollment_id),
                'score': '999.00',
                'status': QuizAttempt.Status.GRADED,
            },
            format='json',
        )
        self.assertEqual(attempt_res.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(attempt_res.data['score'])
        self.assertEqual(attempt_res.data['status'], QuizAttempt.Status.IN_PROGRESS)
        attempt_id = attempt_res.data['attempt_id']

        # Attempting to self-grade on QuizAnswer creation is ignored
        answer_res = self.client.post(
            '/api/quiz-answers/',
            {
                'attempt_id': attempt_id,
                'question_id': str(question.question_id),
                'answer_text': 'Paris',
                'awarded_points': '5.00',
                'grading_status': QuizAnswer.GradingStatus.MANUALLY_GRADED,
            },
            format='json',
        )
        self.assertEqual(answer_res.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(answer_res.data['awarded_points'])
        self.assertEqual(answer_res.data['grading_status'], QuizAnswer.GradingStatus.PENDING)

        # Backdate started_at past time_limit_minutes -> submit expires attempt
        QuizAttempt.objects.filter(pk=attempt_id).update(
            started_at=timezone.now() - timedelta(minutes=20)
        )
        expired_res = self.client.post(
            f'/api/quiz-attempts/{attempt_id}/submit/',
            {},
            format='json',
        )
        self.assertEqual(expired_res.status_code, status.HTTP_400_BAD_REQUEST)
        attempt = QuizAttempt.objects.get(pk=attempt_id)
        self.assertEqual(attempt.status, QuizAttempt.Status.EXPIRED)
