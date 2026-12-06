import re
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from .models import AcceptedAnswer, Question, QuizAnswer, QuizAttempt


def _grade_choice_question(question: Question, answer: QuizAnswer) -> Decimal:
    correct_ids = set(
        question.options.filter(is_correct=True).values_list('option_id', flat=True)
    )
    selected_ids = set(answer.selected_options.values_list('option_id', flat=True))
    if correct_ids and selected_ids == correct_ids:
        return question.points
    return Decimal('0.00')


def _matches_text(student_text: str, accepted: AcceptedAnswer, case_sensitive: bool) -> bool:
    target = accepted.answer_value.strip()
    candidate = student_text.strip()
    if not case_sensitive and accepted.match_mode != AcceptedAnswer.MatchMode.REGEX:
        target = target.lower()
        candidate = candidate.lower()

    if accepted.match_mode == AcceptedAnswer.MatchMode.EXACT:
        return candidate == target
    if accepted.match_mode == AcceptedAnswer.MatchMode.CONTAINS:
        return target in candidate
    if accepted.match_mode == AcceptedAnswer.MatchMode.REGEX:
        flags = 0 if case_sensitive else re.IGNORECASE
        return bool(re.search(accepted.answer_value, student_text.strip(), flags))
    return False


def _grade_short_answer_question(question: Question, answer: QuizAnswer) -> Decimal:
    text = (answer.answer_text or '').strip()
    if not text:
        return Decimal('0.00')
    for accepted in question.accepted_answers.all():
        if _matches_text(text, accepted, question.is_case_sensitive):
            return question.points
    return Decimal('0.00')


def _grade_numeric_question(question: Question, answer: QuizAnswer) -> Decimal:
    try:
        student_value = Decimal((answer.answer_text or '').strip())
    except InvalidOperation:
        return Decimal('0.00')

    tolerance = question.numeric_tolerance or Decimal('0.00')
    for accepted in question.accepted_answers.all():
        try:
            target_value = Decimal(accepted.answer_value.strip())
        except InvalidOperation:
            continue
        if abs(student_value - target_value) <= tolerance:
            return question.points
    return Decimal('0.00')


_AUTO_GRADERS = {
    Question.QuestionType.MULTIPLE_CHOICE: _grade_choice_question,
    Question.QuestionType.MULTI_SELECT: _grade_choice_question,
    Question.QuestionType.TRUE_FALSE: _grade_choice_question,
    Question.QuestionType.SHORT_ANSWER: _grade_short_answer_question,
    Question.QuestionType.NUMERIC: _grade_numeric_question,
}


def auto_grade_answer(answer: QuizAnswer) -> QuizAnswer:
    """Auto-grade objective question types; leave subjective ones pending."""
    grader = _AUTO_GRADERS.get(answer.question.question_type)
    if grader is None:
        if answer.grading_status != QuizAnswer.GradingStatus.MANUALLY_GRADED:
            answer.grading_status = QuizAnswer.GradingStatus.PENDING
            answer.awarded_points = None
            answer.save(update_fields=['grading_status', 'awarded_points'])
        return answer

    answer.awarded_points = grader(answer.question, answer)
    answer.grading_status = QuizAnswer.GradingStatus.AUTO_GRADED
    answer.save(update_fields=['awarded_points', 'grading_status'])
    return answer


def recalculate_attempt_score(attempt: QuizAttempt) -> QuizAttempt:
    """Recompute attempt total score and update attempt status if all answers are graded."""
    answers = list(attempt.answers.all())
    total = sum(
        (answer.awarded_points for answer in answers if answer.awarded_points is not None),
        Decimal('0.00'),
    )
    has_pending = any(
        answer.grading_status == QuizAnswer.GradingStatus.PENDING for answer in answers
    )

    attempt.score = total
    if attempt.status in (QuizAttempt.Status.SUBMITTED, QuizAttempt.Status.GRADED):
        attempt.status = (
            QuizAttempt.Status.SUBMITTED if has_pending else QuizAttempt.Status.GRADED
        )
    attempt.save(update_fields=['score', 'status'])
    return attempt


@transaction.atomic
def submit_quiz_attempt(attempt: QuizAttempt) -> QuizAttempt:
    """Finalize a quiz attempt, auto-grade all objective answers, and calculate score."""
    if attempt.submitted_at is None:
        attempt.submitted_at = timezone.now()
    attempt.status = QuizAttempt.Status.SUBMITTED
    attempt.save(update_fields=['submitted_at', 'status'])

    for answer in attempt.answers.select_related('question').all():
        auto_grade_answer(answer)

    return recalculate_attempt_score(attempt)
