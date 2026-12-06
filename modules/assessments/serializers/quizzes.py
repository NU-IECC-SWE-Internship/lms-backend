from django.db import transaction
from rest_framework import serializers

from modules.courses.models import Lesson
from modules.learning.models import Enrollment

from ..models import (
    AcceptedAnswer,
    Question,
    QuestionOption,
    Quiz,
    QuizAnswer,
    QuizAttempt,
)


class QuizSerializer(serializers.ModelSerializer):
    """Serializer for Quiz CRUD operations."""

    lesson_id = serializers.PrimaryKeyRelatedField(
        source='lesson',
        queryset=Lesson.objects.all(),
    )

    class Meta:
        model = Quiz
        fields = [
            'quiz_id',
            'lesson_id',
            'title',
            'time_limit_minutes',
            'max_attempts',
            'passing_score',
        ]
        read_only_fields = ['quiz_id']


class QuestionOptionInlineSerializer(serializers.ModelSerializer):
    """Serializer for options nested inside Question requests and responses."""

    class Meta:
        model = QuestionOption
        fields = [
            'option_id',
            'option_text',
            'is_correct',
            'position',
        ]
        read_only_fields = ['option_id']


class AcceptedAnswerInlineSerializer(serializers.ModelSerializer):
    """Serializer for accepted answers nested inside Question requests and responses."""

    class Meta:
        model = AcceptedAnswer
        fields = [
            'accepted_answer_id',
            'answer_value',
            'match_mode',
        ]
        read_only_fields = ['accepted_answer_id']


class QuestionSerializer(serializers.ModelSerializer):
    """Serializer for Question CRUD operations with optional nested options and accepted answers."""

    quiz_id = serializers.PrimaryKeyRelatedField(
        source='quiz',
        queryset=Quiz.objects.all(),
    )
    options = QuestionOptionInlineSerializer(many=True, required=False)
    accepted_answers = AcceptedAnswerInlineSerializer(many=True, required=False)

    class Meta:
        model = Question
        fields = [
            'question_id',
            'quiz_id',
            'question_text',
            'question_type',
            'points',
            'position',
            'is_case_sensitive',
            'numeric_tolerance',
            'explanation',
            'options',
            'accepted_answers',
        ]
        read_only_fields = ['question_id']

    @transaction.atomic
    def create(self, validated_data):
        options_data = validated_data.pop('options', [])
        accepted_data = validated_data.pop('accepted_answers', [])
        question = Question.objects.create(**validated_data)
        if options_data:
            QuestionOption.objects.bulk_create(
                [QuestionOption(question=question, **option) for option in options_data]
            )
        if accepted_data:
            AcceptedAnswer.objects.bulk_create(
                [AcceptedAnswer(question=question, **answer) for answer in accepted_data]
            )
        return question

    @transaction.atomic
    def update(self, instance, validated_data):
        options_data = validated_data.pop('options', None)
        accepted_data = validated_data.pop('accepted_answers', None)
        question = super().update(instance, validated_data)

        if options_data is not None:
            question.options.all().delete()
            QuestionOption.objects.bulk_create(
                [QuestionOption(question=question, **option) for option in options_data]
            )
        if accepted_data is not None:
            question.accepted_answers.all().delete()
            AcceptedAnswer.objects.bulk_create(
                [AcceptedAnswer(question=question, **answer) for answer in accepted_data]
            )
        return question


class QuestionOptionSerializer(serializers.ModelSerializer):
    """Serializer for standalone QuestionOption CRUD operations."""

    question_id = serializers.PrimaryKeyRelatedField(
        source='question',
        queryset=Question.objects.all(),
    )

    class Meta:
        model = QuestionOption
        fields = [
            'option_id',
            'question_id',
            'option_text',
            'is_correct',
            'position',
        ]
        read_only_fields = ['option_id']


class AcceptedAnswerSerializer(serializers.ModelSerializer):
    """Serializer for standalone AcceptedAnswer CRUD operations."""

    question_id = serializers.PrimaryKeyRelatedField(
        source='question',
        queryset=Question.objects.all(),
    )

    class Meta:
        model = AcceptedAnswer
        fields = [
            'accepted_answer_id',
            'question_id',
            'answer_value',
            'match_mode',
        ]
        read_only_fields = ['accepted_answer_id']


class QuizAttemptSerializer(serializers.ModelSerializer):
    """Serializer for QuizAttempt CRUD operations."""

    quiz_id = serializers.PrimaryKeyRelatedField(
        source='quiz',
        queryset=Quiz.objects.all(),
    )
    enrollment_id = serializers.PrimaryKeyRelatedField(
        source='enrollment',
        queryset=Enrollment.objects.all(),
    )

    class Meta:
        model = QuizAttempt
        fields = [
            'attempt_id',
            'quiz_id',
            'enrollment_id',
            'started_at',
            'submitted_at',
            'score',
            'status',
        ]
        read_only_fields = ['attempt_id', 'started_at']

    def validate(self, attrs):
        if self.instance is None:
            quiz = attrs['quiz']
            enrollment = attrs['enrollment']
            if quiz.max_attempts is not None:
                existing_count = QuizAttempt.objects.filter(
                    quiz=quiz,
                    enrollment=enrollment,
                ).count()
                if existing_count >= quiz.max_attempts:
                    raise serializers.ValidationError(
                        'Maximum number of attempts reached for this quiz.'
                    )
        return attrs


class QuizAnswerSerializer(serializers.ModelSerializer):
    """Serializer for QuizAnswer CRUD operations with optional selected options."""

    attempt_id = serializers.PrimaryKeyRelatedField(
        source='attempt',
        queryset=QuizAttempt.objects.all(),
    )
    question_id = serializers.PrimaryKeyRelatedField(
        source='question',
        queryset=Question.objects.all(),
    )
    selected_options = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=QuestionOption.objects.all(),
        required=False,
    )

    class Meta:
        model = QuizAnswer
        fields = [
            'answer_id',
            'attempt_id',
            'question_id',
            'answer_text',
            'file_url',
            'awarded_points',
            'grading_status',
            'graded_by',
            'feedback',
            'selected_options',
        ]
        read_only_fields = ['answer_id']

    def validate(self, attrs):
        attempt = attrs.get('attempt', self.instance.attempt if self.instance else None)
        question = attrs.get('question', self.instance.question if self.instance else None)
        if attempt and question and question.quiz_id != attempt.quiz_id:
            raise serializers.ValidationError(
                {'question_id': 'Question does not belong to the attempt quiz.'}
            )
        selected_options = attrs.get('selected_options')
        if selected_options and question:
            for option in selected_options:
                if option.question_id != question.question_id:
                    raise serializers.ValidationError(
                        {'selected_options': 'Selected option does not belong to this question.'}
                    )
        return attrs
