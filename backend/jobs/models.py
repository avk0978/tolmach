import uuid
from django.db import models
from django.utils import timezone
from datetime import timedelta


class TranslationJob(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        ANALYZED = "analyzed", "Analyzed"
        PENDING_PAYMENT = "pending_payment", "Pending Payment"
        PAID = "paid", "Paid"
        PROCESSING = "processing", "Processing"
        DONE = "done", "Done"
        FAILED = "failed", "Failed"
        EXPIRED = "expired", "Expired"

    class OutputFormat(models.TextChoices):
        PDF = "pdf", "PDF"

    class JobType(models.TextChoices):
        PDF   = "pdf",   "PDF"
        TEXT  = "text",  "Text"
        IMAGE = "image", "Image"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Job type
    job_type = models.CharField(max_length=10, choices=JobType.choices, default=JobType.PDF)

    # File info
    original_filename = models.CharField(max_length=255)
    input_file = models.FileField(upload_to="uploads/", null=True, blank=True)
    output_file = models.FileField(upload_to="results/", null=True, blank=True)
    output_format = models.CharField(max_length=10, choices=OutputFormat.choices, default=OutputFormat.PDF)

    # Translation settings
    source_lang = models.CharField(max_length=10, default="AUTO")
    target_lang = models.CharField(max_length=10, default="RU")

    # Analysis results
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)
    char_count = models.IntegerField(default=0)
    page_count = models.IntegerField(default=0)
    is_scanned = models.BooleanField(default=False)
    preview_text = models.TextField(blank=True)

    # Billing
    price_cents = models.IntegerField(default=0)
    payment_ref = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    promo_code = models.ForeignKey(
        'billing.PromoCode', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='jobs',
    )

    # Translation config (set before payment)
    skip_block_indices = models.JSONField(default=list, blank=True)

    # Text job fields
    source_text = models.TextField(blank=True)
    translated_text = models.TextField(blank=True)

    # Error info
    error_message = models.TextField(blank=True)

    def set_expiry(self):
        self.expires_at = timezone.now() + timedelta(hours=24)

    @property
    def price_euros(self):
        return self.price_cents / 100

    def __str__(self):
        return f"{self.original_filename} [{self.status}]"

    class Meta:
        ordering = ["-created_at"]
