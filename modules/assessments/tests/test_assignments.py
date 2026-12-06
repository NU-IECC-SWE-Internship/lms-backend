import uuid
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from ..models import Assignment, Submission
from .helpers import create_assessment_context


class AssignmentAndSubmissionCRUDTests(APITestCase):
    def setUp(self):
        ctx = create_assessment_context('assign')
        self.lesson = ctx['lesson']
        self.other_lesson = ctx['other_lesson']
        self.enrollment = ctx['enrollment']
        self.lesson_id = self.lesson.lesson_id
        self.enrollment_id = self.enrollment.enrollment_id

    def test_assignment_crud_with_files_url_and_late_settings(self):
        files = [
            'https://cdn.example.com/starter-code.zip',
            'https://cdn.example.com/assignment-spec.pdf',
        ]
        create_res = self.client.post(
            '/api/assignments/',
            {
                'lesson_id': str(self.lesson_id),
                'title': 'Essay 1',
                'instructions': 'Write 500 words.',
                'files_url': files,
                'max_score': '100.00',
                'allow_late_submission': False,
                'late_penalty_percent': '15.00',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data['files_url'], files)
        self.assertFalse(create_res.data['allow_late_submission'])
        self.assertEqual(Decimal(create_res.data['late_penalty_percent']), Decimal('15.00'))
        assignment_id = create_res.data['assignment_id']

        Assignment.objects.create(
            lesson=self.other_lesson,
            title='Other Assignment',
            max_score='50.00',
        )

        list_res = self.client.get(f'/api/assignments/?lesson_id={self.lesson_id}')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]['assignment_id'], assignment_id)

        patch_res = self.client.patch(
            f'/api/assignments/{assignment_id}/',
            {'title': 'Updated Essay 1'},
            format='json',
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['title'], 'Updated Essay 1')

        del_res = self.client.delete(f'/api/assignments/{assignment_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Assignment.objects.filter(pk=assignment_id).exists())

    def test_invalid_uuid_filter_and_nonexistent_fk_return_400(self):
        res = self.client.get('/api/assignments/?lesson_id=not-a-uuid')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        bad_fk = self.client.post(
            '/api/assignments/',
            {
                'lesson_id': str(uuid.uuid4()),
                'title': 'Missing Lesson',
                'max_score': '10.00',
            },
            format='json',
        )
        self.assertEqual(bad_fk.status_code, status.HTTP_400_BAD_REQUEST)

    def test_submission_validation_late_detection_and_crud(self):
        past_assignment = Assignment.objects.create(
            lesson=self.lesson,
            title='Past Due Homework',
            max_score='20.00',
            due_at=timezone.now() - timedelta(hours=2),
        )

        empty_res = self.client.post(
            '/api/submissions/',
            {
                'assignment_id': str(past_assignment.assignment_id),
                'enrollment_id': str(self.enrollment_id),
                'status': 'submitted',
            },
            format='json',
        )
        self.assertEqual(empty_res.status_code, status.HTTP_400_BAD_REQUEST)

        late_res = self.client.post(
            '/api/submissions/',
            {
                'assignment_id': str(past_assignment.assignment_id),
                'enrollment_id': str(self.enrollment_id),
                'answer_text': 'Here is my late solution.',
            },
            format='json',
        )
        self.assertEqual(late_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(late_res.data['status'], Submission.Status.LATE)
        submission_id = late_res.data['submission_id']

        by_assignment = self.client.get(
            f'/api/assignments/{past_assignment.assignment_id}/submissions/'
        )
        self.assertEqual(by_assignment.status_code, status.HTTP_200_OK)
        self.assertEqual(len(by_assignment.data), 1)

        update_res = self.client.patch(
            f'/api/submissions/{submission_id}/',
            {'file_url': 'https://cdn.example.com/submission.pdf'},
            format='json',
        )
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['file_url'], 'https://cdn.example.com/submission.pdf')

        del_res = self.client.delete(f'/api/submissions/{submission_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)

    def test_single_submission_per_enrollment_and_disallow_late_submission(self):
        strict_assignment = Assignment.objects.create(
            lesson=self.lesson,
            title='Strict Deadline Lab',
            max_score=Decimal('50.00'),
            due_at=timezone.now() - timedelta(minutes=30),
            allow_late_submission=False,
        )
        blocked_res = self.client.post(
            '/api/submissions/',
            {
                'assignment_id': str(strict_assignment.assignment_id),
                'enrollment_id': str(self.enrollment_id),
                'answer_text': 'Too late!',
            },
            format='json',
        )
        self.assertEqual(blocked_res.status_code, status.HTTP_400_BAD_REQUEST)

        open_assignment = Assignment.objects.create(
            lesson=self.lesson,
            title='Draftable Homework',
            max_score=Decimal('50.00'),
            due_at=timezone.now() + timedelta(days=1),
        )
        draft_res = self.client.post(
            '/api/submissions/',
            {
                'assignment_id': str(open_assignment.assignment_id),
                'enrollment_id': str(self.enrollment_id),
                'status': Submission.Status.DRAFT,
                'answer_text': 'Work in progress',
            },
            format='json',
        )
        self.assertEqual(draft_res.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(draft_res.data['submitted_at'])
        sub_id = draft_res.data['submission_id']

        dup_res = self.client.post(
            '/api/submissions/',
            {
                'assignment_id': str(open_assignment.assignment_id),
                'enrollment_id': str(self.enrollment_id),
                'answer_text': 'Second submission should fail',
            },
            format='json',
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        submit_draft_res = self.client.patch(
            f'/api/submissions/{sub_id}/',
            {'status': Submission.Status.SUBMITTED},
            format='json',
        )
        self.assertEqual(submit_draft_res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(submit_draft_res.data['submitted_at'])
        self.assertEqual(submit_draft_res.data['status'], Submission.Status.SUBMITTED)
