from celery import shared_task

from apps.practice import pipeline
from apps.practice.models import AttemptStatus, SpeakingAttempt, WritingSubmission
from apps.tutor import limits


@shared_task(bind=True, max_retries=0, acks_late=True)
def evaluate_speaking_task(self, attempt_id: int):
    attempt = SpeakingAttempt.objects.select_related("task", "student__classroom").get(pk=attempt_id)
    pipeline.evaluate_speaking(attempt)
    return attempt.status


@shared_task(bind=True, max_retries=0, acks_late=True)
def evaluate_writing_task(self, submission_id: int):
    sub = WritingSubmission.objects.select_related("task", "student__classroom").get(pk=submission_id)
    pipeline.evaluate_writing(sub)
    if sub.status == AttemptStatus.FAILED:
        limits.refund_writing(sub.student)
    return sub.status
