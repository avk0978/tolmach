from celery import shared_task
from django.conf import settings
import os

from .models import TranslationJob
from core.extractor import extract_auto, count_chars
from core.claude import translate_chunks, calculate_price_cents
from core.builder import build_docx, build_pdf


@shared_task
def analyze_job(job_id: str):
    """Extract text, count chars, generate 300-char preview translation."""
    try:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.ANALYZED
        job.save()

        pages, scanned = extract_auto(job.input_file.path)
        char_count = count_chars(pages)

        preview_source = ""
        for page in pages:
            preview_source += page["text"]
            if len(preview_source) >= settings.PREVIEW_CHARS:
                break
        preview_source = preview_source[:settings.PREVIEW_CHARS]

        from core.claude import translate_text
        preview_translated = translate_text(
            preview_source, job.source_lang, job.target_lang, quality="haiku"
        )

        job.is_scanned = scanned
        job.char_count = char_count
        job.page_count = len(pages)
        job.preview_text = preview_translated
        job.price_cents = calculate_price_cents(char_count)
        job.status = TranslationJob.Status.PENDING_PAYMENT
        job.save()

    except Exception as e:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.FAILED
        job.error_message = str(e)
        job.save()


@shared_task
def translate_job(job_id: str):
    """Translate full document after payment confirmed."""
    try:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.PROCESSING
        job.save()

        pages, _ = extract_auto(job.input_file.path)

        quality = "sonnet" if job.char_count > 50_000 else "haiku"

        translated_pages = []
        for page in pages:
            translated_text = translate_chunks(
                page["text"], job.source_lang, job.target_lang, quality
            )
            translated_pages.append({"page": page["page"], "text": translated_text})

        output_dir = os.path.join(settings.MEDIA_ROOT, "results")
        os.makedirs(output_dir, exist_ok=True)

        if job.output_format == TranslationJob.OutputFormat.DOCX:
            filename = f"{job.id}.docx"
            build_docx(translated_pages, os.path.join(output_dir, filename))
        else:
            filename = f"{job.id}.pdf"
            build_pdf(translated_pages, os.path.join(output_dir, filename))

        job.output_file = f"results/{filename}"
        job.status = TranslationJob.Status.DONE
        job.save()

    except Exception as e:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.FAILED
        job.error_message = str(e)
        job.save()
