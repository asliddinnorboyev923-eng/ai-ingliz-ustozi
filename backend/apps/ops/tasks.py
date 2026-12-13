import logging

from celery import shared_task
from django.conf import settings

from apps.practice.analytics import daily_costs
from apps.tutor.limits import tashkent_today

log = logging.getLogger(__name__)


@shared_task
def daily_cost_alerts():
    """Kunlik xarajati chegaradan oshgan o'quvchilar (DAILY_COST_ALERT_UZS) — logga va admin uchun."""
    over = [r for r in daily_costs(tashkent_today()) if r["uzs"] > settings.DAILY_COST_ALERT_UZS]
    for r in over:
        log.warning("Xarajat ogohlantirishi: o'quvchi #%s — %s so'm", r["student_id"], r["uzs"])
    return over
