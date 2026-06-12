from celery import shared_task
from django.conf import settings
import os

from .models import TranslationJob
from core.extractor import extract_auto, extract_blocks, count_chars
from core.claude import translate_chunks, translate_blocks, calculate_price_cents
from core.builder import build_pdf, build_pdf_inplace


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

        # Text job: translate source_text directly, no file
        if job.job_type == TranslationJob.JobType.TEXT:
            job.translated_text = translate_chunks(
                job.source_text, job.source_lang, job.target_lang, quality="sonnet"
            )
            job.status = TranslationJob.Status.DONE
            job.save()
            return

        quality = "sonnet" if job.char_count > 50_000 else "haiku"
        output_dir = os.path.join(settings.MEDIA_ROOT, "results")
        os.makedirs(output_dir, exist_ok=True)
        filename = f"{job.id}.pdf"
        output_path = os.path.join(output_dir, filename)

        if job.is_scanned:
            # Scanned PDF: Vision OCR → translate text → build new text PDF
            pages, _ = extract_auto(job.input_file.path)
            translated_pages = [
                {"page": p["page"], "text": translate_chunks(p["text"], job.source_lang, job.target_lang, quality)}
                for p in pages
            ]
            build_pdf(translated_pages, output_path)
        else:
            # Native PDF: in-place block replacement with layout preservation
            blocks = extract_blocks(job.input_file.path)
            translated = translate_blocks(
                blocks, job.source_lang, job.target_lang, quality,
                skip_block_indices=list(job.skip_block_indices or []),
            )
            build_pdf_inplace(job.input_file.path, translated, output_path)

        job.output_file = f"results/{filename}"
        job.status = TranslationJob.Status.DONE
        job.save()

    except Exception as e:
        job = TranslationJob.objects.get(id=job_id)
        job.status = TranslationJob.Status.FAILED
        job.error_message = str(e)
        job.save()
