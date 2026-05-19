from rest_framework import serializers
from .models import TranslationJob


class JobUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    source_lang = serializers.CharField(max_length=10, default="AUTO")
    target_lang = serializers.CharField(max_length=10, default="RU")
    output_format = serializers.ChoiceField(choices=["docx", "pdf"], default="docx")


class JobStatusSerializer(serializers.ModelSerializer):
    price_euros = serializers.ReadOnlyField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = TranslationJob
        fields = [
            "id", "status", "original_filename",
            "char_count", "page_count", "is_scanned",
            "source_lang", "target_lang", "output_format",
            "preview_text", "price_cents", "price_euros",
            "created_at", "expires_at", "download_url",
        ]

    def get_download_url(self, obj):
        if obj.status == TranslationJob.Status.DONE and obj.output_file:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.output_file.url)
        return None
