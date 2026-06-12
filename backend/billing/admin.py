from django.contrib import admin
from django.db.models import Sum, Count, Q

from .models import PromoCode, DictionaryEntry

# Claude Haiku ~$1.80/million chars, at ~0.92 USD/EUR → ≈ €1.65/million = 165 euro-cents/million
_HAIKU_COST_CENTS_PER_MILLION = 165


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = [
        "code", "discount_type", "discount_percent", "is_active",
        "use_count", "max_uses",
        "jobs_done", "total_chars", "api_cost_display",
        "created_at",
    ]
    list_editable = ["is_active"]
    search_fields = ["code"]
    list_filter = ["discount_type", "is_active"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _jobs_done=Count(
                "jobs",
                filter=Q(jobs__status="done"),
            ),
            _total_chars=Sum(
                "jobs__char_count",
                filter=Q(jobs__status="done"),
            ),
        )

    @admin.display(description="Джобів виконано", ordering="_jobs_done")
    def jobs_done(self, obj):
        return obj._jobs_done

    @admin.display(description="Символів", ordering="_total_chars")
    def total_chars(self, obj):
        chars = obj._total_chars or 0
        return f"{chars:,}"

    @admin.display(description="Витрати API (€)", ordering="_total_chars")
    def api_cost_display(self, obj):
        chars = obj._total_chars or 0
        cost = chars * _HAIKU_COST_CENTS_PER_MILLION / 1_000_000 / 100
        return f"€{cost:.2f}"


@admin.register(DictionaryEntry)
class DictionaryEntryAdmin(admin.ModelAdmin):
    list_display = ["term", "note", "created_at"]
    search_fields = ["term"]
