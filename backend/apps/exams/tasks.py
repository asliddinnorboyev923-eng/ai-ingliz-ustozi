from celery import shared_task

from apps.exams.models import MockSectionResult
from apps.exams.services import evaluate_open


@shared_task(max_retries=0, acks_late=True)
def evaluate_mock_section(result_id: int):
    result = MockSectionResult.objects.select_related("section__exam", "section__rubric", "attempt__student").get(
        pk=result_id
    )
    return evaluate_open(result).status
