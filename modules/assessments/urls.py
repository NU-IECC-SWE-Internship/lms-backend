from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AcceptedAnswerViewSet,
    AssignmentViewSet,
    GradeViewSet,
    QuestionOptionViewSet,
    QuestionViewSet,
    QuizAnswerGradingViewSet,
    QuizAnswerViewSet,
    QuizAttemptViewSet,
    QuizViewSet,
    SubmissionViewSet,
)

router = DefaultRouter()
router.register('assignments', AssignmentViewSet, basename='assignment')
router.register('submissions', SubmissionViewSet, basename='submission')
router.register('grades', GradeViewSet, basename='grade')
router.register('grading/quiz-answers', QuizAnswerGradingViewSet, basename='quiz-answer-grading')
router.register('quizzes', QuizViewSet, basename='quiz')
router.register('questions', QuestionViewSet, basename='question')
router.register('question-options', QuestionOptionViewSet, basename='question-option')
router.register('accepted-answers', AcceptedAnswerViewSet, basename='accepted-answer')
router.register('quiz-attempts', QuizAttemptViewSet, basename='quiz-attempt')
router.register('quiz-answers', QuizAnswerViewSet, basename='quiz-answer')

urlpatterns = [
    path('', include(router.urls)),
]
