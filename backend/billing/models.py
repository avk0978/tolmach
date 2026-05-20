from django.db import models


class PromoCode(models.Model):
    class DiscountType(models.TextChoices):
        FREE = "free", "Бесплатно"
        PERCENT = "percent", "Скидка %"

    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=10, choices=DiscountType.choices)
    discount_percent = models.IntegerField(default=0, help_text="0–100, используется при типе 'percent'")
    is_active = models.BooleanField(default=True)
    max_uses = models.IntegerField(null=True, blank=True, help_text="Пусто = неограничено")
    use_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.discount_type == self.DiscountType.FREE:
            return f"{self.code} (бесплатно)"
        return f"{self.code} (-{self.discount_percent}%)"

    class Meta:
        ordering = ["-created_at"]
