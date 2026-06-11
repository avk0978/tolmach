from rest_framework import serializers
from .models import TranslationJob


class JobUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    source_lang = serializers.CharField(max_length=10, default="AUTO")
    target_lang = serializers.CharField(max_length=10, default="RU")
    output_format = serializers.ChoiceField(choices=["pdf"], default="pdf")


class JobStatusSerializer(serializers.ModelSerializer):
    price_euros = serializers.ReadOnlyField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = TranslationJob
        fields = [
            "id", "status", "job_type", "original_filename",
            "char_count", "page_count", "is_scanned",
            "source_lang", "target_lang", "output_format",
            "preview_text", "price_cents", "price_euros",
            "created_at", "expires_at", "download_url",
            "skip_block_indices", "translated_text",
        ]

    def get_download_url(self, obj):
        if obj.status == TranslationJob.Status.DONE and obj.output_file:
            return f"/api/jobs/{obj.id}/download"
        return None
