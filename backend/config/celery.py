import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("ustoz")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    # Har yakshanba 18:00 (Toshkent) — ota-onalarga haftalik hisobot
    "weekly-parent-reports": {
        "task": "apps.parents.tasks.send_weekly_reports",
        "schedule": crontab(hour=18, minute=0, day_of_week="sun"),
    },
    # Har kuni 23:30 — kunlik xarajat ogohlantirishi
    "daily-cost-alerts": {
        "task": "apps.ops.tasks.daily_cost_alerts",
        "schedule": crontab(hour=23, minute=30),
    },
}
