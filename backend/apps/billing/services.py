"""Narx hisoblash va to'lov (to'lov tizimi hali tanlanmagan → fake provayder)."""

import secrets
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.billing.models import Payment, Plan, Subscription

PREPAID_MONTHS_FOR_BONUS = 9  # 9 oy oldindan to'lansa — 1 oy bepul


@dataclass
class Quote:
    plan: Plan
    months: int
    bonus_months: int
    amount_uzs: int

    def as_dict(self):
        return {
            "plan": self.plan.code,
            "plan_name": self.plan.name,
            "months": self.months,
            "bonus_months": self.bonus_months,
            "total_months": self.months + self.bonus_months,
            "monthly_price_uzs": self.plan.monthly_price_uzs,
            "amount_uzs": self.amount_uzs,
        }


def quote(plan: Plan, months: int) -> Quote:
    if months < 1 or months > 12:
        raise ValueError("Oylar soni 1–12 oralig'ida bo'lsin.")
    bonus = 1 if months >= PREPAID_MONTHS_FOR_BONUS else 0
    return Quote(plan=plan, months=months, bonus_months=bonus, amount_uzs=plan.monthly_price_uzs * months)


@transaction.atomic
def create_checkout(*, plan: Plan, months: int, students, payer=None, school=None) -> Payment:
    q = quote(plan, months)
    students = list(students)
    if not students or len(students) > plan.max_students:
        raise ValueError(f"Bu paket {plan.max_students} ta o'quvchi uchun.")
    sub = Subscription.objects.create(
        plan=plan, payer=payer, school=school, months=q.months, bonus_months=q.bonus_months, amount_uzs=q.amount_uzs
    )
    sub.students.set(students)
    provider = settings.PAYMENT_PROVIDER
    payment = Payment.objects.create(
        subscription=sub, provider=provider, amount_uzs=q.amount_uzs, external_id=f"{provider}-{secrets.token_hex(8)}"
    )
    if provider == "fake":
        payment.checkout_url = f"{settings.FRONTEND_URL.rstrip('/')}/tolov/{payment.external_id}"
        payment.save(update_fields=["checkout_url"])
    else:
        raise NotImplementedError("Haqiqiy to'lov tizimi (Click/Payme/Uzum) hali ulanmagan.")
    return payment


@transaction.atomic
def mark_paid(payment: Payment) -> Subscription:
    if payment.status == Payment.Status.PAID:
        return payment.subscription
    payment.status, payment.paid_at = Payment.Status.PAID, timezone.now()
    payment.save(update_fields=["status", "paid_at"])
    sub = payment.subscription
    today = timezone.localdate()
    sub.status = Subscription.Status.ACTIVE
    sub.starts_on = today
    sub.ends_on = today + timedelta(days=30 * (sub.months + sub.bonus_months))
    sub.save()
    return sub
