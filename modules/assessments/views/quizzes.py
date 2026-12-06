from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from modules.common.utils import filter_by_uuid_param

from ..models import (
    AcceptedAnswer,
    Question,
    QuestionOption,
    Quiz,
    QuizAnswer,
    QuizAttempt,
)
from ..serializers import (
    AcceptedAnswerSerializer,
    QuestionOptionSerializer,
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
        return filter_by_uuid_param(super().get_queryset(), self.request, 'lesson_id')

    @action(detail=True, methods=['get'], url_path='questions')
    def list_questions(self, request, quiz_id=None):
        """List all questions (with options and accepted answers) for this quiz."""
        quiz = self.get_object()
        questions = quiz.questions.prefetch_related('options', 'accepted_answers').all()
        serializer = QuestionSerializer(questions, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='start-attempt')
    def start_attempt(self, request, quiz_id=None):
        """Create a new in-progress QuizAttempt for an enrollment_id."""
        quiz = self.get_object()
        serializer = QuizAttemptSerializer(
            data={
                'quiz_id': str(quiz.quiz_id),
                'enrollment_id': request.data.get('enrollment_id'),
            }
        )
        serializer.is_valid(raise_exception=True)
        attempt = serializer.save()
        return Response(QuizAttemptSerializer(attempt).data, status=status.HTTP_201_CREATED)


class QuestionViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for quiz questions."""

    queryset = Question.objects.prefetch_related('options', 'accepted_answers').all()
    serializer_class = QuestionSerializer
    lookup_field = 'question_id'

    def get_queryset(self):
        queryset = filter_by_uuid_param(super().get_queryset(), self.request, 'quiz_id')
        question_type = self.request.query_params.get('question_type')
        if question_type:
            queryset = queryset.filter(question_type=question_type)
        return queryset


class QuestionOptionViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for question options."""

    queryset = QuestionOption.objects.all()
    serializer_class = QuestionOptionSerializer
    lookup_field = 'option_id'

    def get_queryset(self):
        return filter_by_uuid_param(super().get_queryset(), self.request, 'question_id')


class AcceptedAnswerViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for accepted short/numeric answers."""

    queryset = AcceptedAnswer.objects.all()
    serializer_class = AcceptedAnswerSerializer
    lookup_field = 'accepted_answer_id'

    def get_queryset(self):
        return filter_by_uuid_param(super().get_queryset(), self.request, 'question_id')


class QuizAttemptViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for quiz attempts, submission, and auto-grading."""

    queryset = QuizAttempt.objects.select_related('quiz').all()
    serializer_class = QuizAttemptSerializer
    lookup_field = 'attempt_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = filter_by_uuid_param(queryset, self.request, 'quiz_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'enrollment_id')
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

    @action(detail=True, methods=['get'], url_path='answers')
    def list_answers(self, request, attempt_id=None):
        """List all answers (with selected options) for this quiz attempt."""
        attempt = self.get_object()
        answers = attempt.answers.prefetch_related('selected_options').all()
        return Response(QuizAnswerSerializer(answers, many=True).data)


class QuizAnswerViewSet(viewsets.ModelViewSet):
    """CRUD endpoints for student quiz answers."""

    queryset = QuizAnswer.objects.prefetch_related('selected_options').all()
    serializer_class = QuizAnswerSerializer
    lookup_field = 'answer_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = filter_by_uuid_param(queryset, self.request, 'attempt_id')
        queryset = filter_by_uuid_param(queryset, self.request, 'question_id')
        grading_status = self.request.query_params.get('grading_status')
        if grading_status:
            queryset = queryset.filter(grading_status=grading_status)
        return queryset
