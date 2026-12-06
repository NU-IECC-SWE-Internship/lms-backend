from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from ..models import (
    Question,
    Quiz,
    QuizAnswer,
    QuizAttempt,
)
from ..serializers import (
    QuestionSerializer,
    QuizAnswerSerializer,
    QuizAttemptSerializer,
    QuizSerializer,
)
from ..services import submit_quiz_attempt


class QuizViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for quizzes."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer
    lookup_field = 'quiz_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        lesson_id = self.request.query_params.get('lesson_id')
        if lesson_id:
            queryset = queryset.filter(lesson_id=lesson_id)
        return queryset


class QuestionViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for quiz questions."""

    queryset = Question.objects.prefetch_related('options', 'accepted_answers').all()
    serializer_class = QuestionSerializer
    lookup_field = 'question_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        quiz_id = self.request.query_params.get('quiz_id')
        if quiz_id:
            queryset = queryset.filter(quiz_id=quiz_id)
        question_type = self.request.query_params.get('question_type')
        if question_type:
            queryset = queryset.filter(question_type=question_type)
        return queryset


class QuizAttemptViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for quiz attempts, submission, and auto-grading."""

    queryset = QuizAttempt.objects.select_related('quiz').all()
    serializer_class = QuizAttemptSerializer
    lookup_field = 'attempt_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        quiz_id = self.request.query_params.get('quiz_id')
        if quiz_id:
            queryset = queryset.filter(quiz_id=quiz_id)
        enrollment_id = self.request.query_params.get('enrollment_id')
        if enrollment_id:
            queryset = queryset.filter(enrollment_id=enrollment_id)
        attempt_status = self.request.query_params.get('status')
        if attempt_status:
            queryset = queryset.filter(status=attempt_status)
        return queryset

    @action(detail=True, methods=['post'], url_path='submit')
    @transaction.atomic
    def submit(self, request, attempt_id=None):
        """Submit an attempt, optionally saving inline answers, and run auto-grading."""
        attempt = self.get_object()
        if attempt.status != QuizAttempt.Status.IN_PROGRESS:
            return Response(
                {'detail': f'Attempt is already {attempt.status}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        time_limit = attempt.quiz.time_limit_minutes
        if time_limit is not None and timezone.now() > attempt.started_at + timedelta(minutes=time_limit):
            attempt.status = QuizAttempt.Status.EXPIRED
            attempt.save(update_fields=['status'])
            return Response(
                {'detail': 'Quiz time limit has expired.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        answer_items = request.data.get('answers')
        if answer_items is not None:
            if not isinstance(answer_items, list):
                return Response(
                    {'answers': 'Expected a list of answer payloads.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            for item in answer_items:
                payload = dict(item)
                payload['attempt_id'] = str(attempt.attempt_id)
                existing_answer = QuizAnswer.objects.filter(
                    attempt=attempt,
                    question_id=payload.get('question_id'),
                ).first()
                answer_serializer = QuizAnswerSerializer(
                    instance=existing_answer,
                    data=payload,
                )
                answer_serializer.is_valid(raise_exception=True)
                answer_serializer.save()

        submit_quiz_attempt(attempt)
        return Response(QuizAttemptSerializer(attempt).data, status=status.HTTP_200_OK)


class QuizAnswerViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for student quiz answers."""

    queryset = QuizAnswer.objects.prefetch_related('selected_options').all()
    serializer_class = QuizAnswerSerializer
    lookup_field = 'answer_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        attempt_id = self.request.query_params.get('attempt_id')
        if attempt_id:
            queryset = queryset.filter(attempt_id=attempt_id)
        question_id = self.request.query_params.get('question_id')
        if question_id:
            queryset = queryset.filter(question_id=question_id)
        grading_status = self.request.query_params.get('grading_status')
        if grading_status:
            queryset = queryset.filter(grading_status=grading_status)
        return queryset
