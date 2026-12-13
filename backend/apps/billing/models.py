from django.db import models

from apps.accounts.models import School, StudentProfile, User


class Plan(models.Model):
    """Paketlar: individual 79 000, oila-2 139 000, oila-3 189 000 so'm/oy."""

    code = models.SlugField(max_length=30, unique=True)
    name = models.CharField(max_length=100)
    monthly_price_uzs = models.PositiveIntegerField()
    max_students = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.name} — {self.monthly_price_uzs:,} so'm"


class Subscription(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "To'lov kutilmoqda"
        ACTIVE = "active", "Faol"
        EXPIRED = "expired", "Tugagan"
        CANCELLED = "cancelled", "Bekor qilingan"

    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    payer = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="subscriptions")
    school = models.ForeignKey(School, null=True, blank=True, on_delete=models.SET_NULL, related_name="subscriptions")
    students = models.ManyToManyField(StudentProfile, related_name="subscriptions")
    months = models.PositiveSmallIntegerField(default=1)
    bonus_months = models.PositiveSmallIntegerField(default=0)
    amount_uzs = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Payment(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Yaratildi"
        PAID = "paid", "To'landi"
        FAILED = "failed", "Xato"

    subscription = models.ForeignKey(Subscription, on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(max_length=30)
    external_id = models.CharField(max_length=100, blank=True)
    amount_uzs = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CREATED)
    checkout_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
