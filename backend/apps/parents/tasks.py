from celery import shared_task
from django.utils import timezone

from apps.accounts.models import StudentProfile
from apps.parents import reports, telegram
from apps.parents.models import ParentLink, WeeklyReport


def send_report_for(student, today=None) -> WeeklyReport:
    stats = reports.build_stats(student, today)
    text = reports.render_text(student, stats)
    report, _ = WeeklyReport.objects.update_or_create(
        student=student, week_start=stats["week_start"], defaults={"stats": stats, "text": text}
    )
    if report.status == WeeklyReport.Status.SENT:
        return report
    links = ParentLink.objects.filter(student=student, is_active=True).exclude(telegram_chat_id="")
    if not links:
        report.status = WeeklyReport.Status.SKIPPED
        report.save(update_fields=["status"])
        return report
    try:
        for link in links:
            telegram.send_message(link.telegram_chat_id, text)
        report.status, report.sent_at, report.error = WeeklyReport.Status.SENT, timezone.now(), ""
    except Exception as exc:
        report.status, report.error = WeeklyReport.Status.FAILED, str(exc)[:500]
    report.save()
    return report


@shared_task
def send_weekly_reports():
    counts = {}
    for student in StudentProfile.objects.filter(classroom__uses_platform=True).select_related("classroom"):
        r = send_report_for(student)
        counts[r.status] = counts.get(r.status, 0) + 1
    return counts
