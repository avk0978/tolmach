from celery import shared_task
from django.conf import settings
import os

from .models import TranslationJob
from core.extractor import extract_auto, extract_blocks, count_chars
from core.claude import translate_chunks, translate_blocks, calculate_price_cents
from core.builder import build_docx, build_pdf, build_pdf_inplace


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

        quality = "sonnet" if job.char_count > 50_000 else "haiku"
        output_dir = os.path.join(settings.MEDIA_ROOT, "results")
        os.makedirs(output_dir, exist_ok=True)

        if job.output_format == TranslationJob.OutputFormat.DOCX:
            pages, _ = extract_auto(job.input_file.path)
            translated_pages = [
                {"page": p["page"], "text": translate_chunks(p["text"], job.source_lang, job.target_lang, quality)}
                for p in pages
            ]
            filename = f"{job.id}.docx"
            build_docx(translated_pages, os.path.join(output_dir, filename))

        elif job.is_scanned:
            # Scanned PDF has no selectable text; build a new text-based PDF
            pages, _ = extract_auto(job.input_file.path)
            translated_pages = [
                {"page": p["page"], "text": translate_chunks(p["text"], job.source_lang, job.target_lang, quality)}
                for p in pages
            ]
            filename = f"{job.id}.pdf"
            build_pdf(translated_pages, os.path.join(output_dir, filename))

        else:
            # Native PDF: in-place text replacement with layout preservation
            blocks = extract_blocks(job.input_file.path)
            translated = translate_blocks(blocks, job.source_lang, job.target_lang, quality)
            filename = f"{job.id}.pdf"
            build_pdf_inplace(job.input_file.path, translated, os.path.join(output_dir, filename))

        job.output_file = f"results/{filename}"
        job.status = TranslationJob.Status.DONE
        job.save()

    except Exception as e:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.FAILED
        job.error_message = str(e)
        job.save()
