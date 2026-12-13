from django.conf import settings
from django.contrib import admin
from django.db.models import Count, Sum

from apps.ops.models import AICall, TTSCache, VideoProgress


@admin.register(AICall)
class AICallAdmin(admin.ModelAdmin):
    """Xarajat hisoboti: ro'yxat tepasida turi va maqsadi bo'yicha jami so'm."""

    list_display = [
        "created_at",
        "kind",
        "provider",
        "model",
        "purpose",
        "student",
        "cost_usd",
        "latency_ms",
        "cached",
        "success",
    ]
    list_filter = ["kind", "provider", "purpose", "success", "cached"]
    date_hierarchy = "created_at"

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        try:
            qs = response.context_data["cl"].queryset
        except (AttributeError, KeyError):
            return response
        rows = qs.values("kind", "purpose").annotate(n=Count("id"), usd=Sum("cost_usd")).order_by("-usd")
        summary = [
            f"{r['kind']}/{r['purpose']}: {r['n']} ta, {float(r['usd'] or 0) * settings.USD_TO_UZS:,.0f} so'm"
            for r in rows
        ]
        self.message_user(request, " | ".join(summary) or "Chaqiruvlar yo'q")
        return response


admin.site.register([TTSCache, VideoProgress])
