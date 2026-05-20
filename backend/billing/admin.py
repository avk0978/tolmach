from django.contrib import admin
from .models import PromoCode


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ["code", "discount_type", "discount_percent", "is_active", "use_count", "max_uses", "created_at"]
    list_editable = ["is_active"]
    search_fields = ["code"]
    list_filter = ["discount_type", "is_active"]
