from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.accounts.views import LoginThrottle
from apps.billing import services
from apps.billing.models import Payment, Plan
from apps.parents.models import ParentLink


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def plans(request):
    return Response(
        [
            {"code": p.code, "name": p.name, "monthly_price_uzs": p.monthly_price_uzs, "max_students": p.max_students}
            for p in Plan.objects.filter(is_active=True)
        ]
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def quote(request):
    plan = get_object_or_404(Plan, code=request.query_params.get("plan"), is_active=True)
    try:
        q = services.quote(plan, int(request.query_params.get("months", 1)))
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=400)
    return Response(q.as_dict())


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def checkout(request):
    """Ota-ona maktab bergan havola kodi(lar)i bilan to'laydi: {plan, months, codes: [...]}."""
    plan = get_object_or_404(Plan, code=request.data.get("plan"), is_active=True)
    codes = request.data.get("codes") or []
    if not isinstance(codes, list) or not codes:
        return Response({"detail": "Kamida bitta farzand havola kodi kerak."}, status=400)
    links = ParentLink.objects.filter(code__in=codes, is_active=True).select_related("student")
    students = {link.student for link in links}
    if len(links) != len(set(codes)):
        return Response({"detail": "Havola kodlaridan biri noto'g'ri."}, status=400)
    try:
        payment = services.create_checkout(plan=plan, months=int(request.data.get("months", 1)), students=students)
    except ValueError as exc:
        return Response({"detail": str(exc)}, status=400)
    except NotImplementedError as exc:
        return Response({"detail": str(exc)}, status=503)
    return Response(
        {"payment_id": payment.external_id, "amount_uzs": payment.amount_uzs, "checkout_url": payment.checkout_url},
        status=201,
    )


@api_view(["GET", "POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def fake_payment(request, external_id):
    """Faqat PAYMENT_PROVIDER=fake: demo to'lov sahifasi uchun."""
    if settings.PAYMENT_PROVIDER != "fake":
        return Response(status=404)
    payment = get_object_or_404(Payment, external_id=external_id, provider="fake")
    if request.method == "POST":
        sub = services.mark_paid(payment)
        return Response({"status": payment.status, "subscription": {"status": sub.status, "ends_on": sub.ends_on}})
    return Response(
        {
            "status": payment.status,
            "amount_uzs": payment.amount_uzs,
            "plan": payment.subscription.plan.name,
            "months": payment.subscription.months,
            "bonus_months": payment.subscription.bonus_months,
        }
    )
