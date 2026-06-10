from django.conf import settings
from django.http import FileResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser

from .models import TranslationJob
from .serializers import JobUploadSerializer, JobStatusSerializer
from .tasks import analyze_job, translate_job
from core.extractor import extract_blocks, classify_block
from core.builder import build_pdf_debug, build_pdf_highlight_skipped


class JobUploadView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        serializer = JobUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        file = data["file"]

        if file.size > settings.UPLOAD_MAX_MB * 1024 * 1024:
            return Response(
                {"error": f"File too large. Maximum {settings.UPLOAD_MAX_MB}MB."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        job = TranslationJob.objects.create(
            original_filename=file.name,
            input_file=file,
            source_lang=data["source_lang"],
            target_lang=data["target_lang"],
            output_format=data["output_format"],
            status=TranslationJob.Status.UPLOADED,
        )
        job.set_expiry()
        job.save()

        analyze_job.delay(str(job.id))

        return Response(
            JobStatusSerializer(job, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class JobStatusView(APIView):
    def get(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        return Response(JobStatusSerializer(job, context={"request": request}).data)


class JobDebugView(APIView):
    def get(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if not job.input_file:
            return Response({"error": "No input file."}, status=status.HTTP_400_BAD_REQUEST)

        use_vision = request.query_params.get("vision") == "1"

        blocks = extract_blocks(job.input_file.path)

        if use_vision:
            from core.claude import vision_refine_blocks
            blocks = vision_refine_blocks(blocks, job.input_file.path, quality="haiku")

        result = []
        for i, block in enumerate(blocks):
            will_translate, skip_reason = classify_block(block)
            entry = {
                "index": i + 1,
                "page": block["page"],
                "type": block["type"],
                "will_translate": will_translate,
                "skip_reason": skip_reason,
                "full_text": None,
                "lines": [],
            }
            if block["type"] == "text":
                lines = block.get("lines", [])
                entry["lines"] = [
                    {
                        "text": l["text"],
                        "size": round(l["size"], 1),
                        "bold": l.get("bold", False),
                        "italic": l.get("italic", False),
                        "line_type": l.get("line_type", "prose"),
                    }
                    for l in lines
                ]
                entry["full_text"] = "\n".join(l["text"] for l in lines)
            result.append(entry)

        translatable = sum(1 for b in result if b["will_translate"])
        return Response({
            "filename": job.original_filename,
            "variant": "v4-vision" if use_vision else "v1-unicode",
            "total_blocks": len(result),
            "translatable": translatable,
            "skipped": len(result) - translatable,
            "blocks": result,
        })


class JobDebugPdfView(APIView):
    def get(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if not job.input_file:
            return Response({"error": "No input file."}, status=status.HTTP_400_BAD_REQUEST)

        import tempfile
        blocks = extract_blocks(job.input_file.path)
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.close()
        build_pdf_debug(job.input_file.path, blocks, tmp.name)

        return FileResponse(
            open(tmp.name, "rb"),
            as_attachment=True,
            filename=f"debug_{job.original_filename}",
            content_type="application/pdf",
        )


class JobHighlightPdfView(APIView):
    def get(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if not job.input_file:
            return Response({"error": "No input file."}, status=status.HTTP_400_BAD_REQUEST)

        import tempfile
        blocks = extract_blocks(job.input_file.path)
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.close()
        build_pdf_highlight_skipped(job.input_file.path, blocks, tmp.name)

        return FileResponse(
            open(tmp.name, "rb"),
            as_attachment=False,
            filename=f"preview_{job.original_filename}",
            content_type="application/pdf",
        )


class JobStartView(APIView):
    """Start translation immediately (bypasses payment — for testing)."""

    def post(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if job.status not in (
            TranslationJob.Status.PENDING_PAYMENT,
            TranslationJob.Status.ANALYZED,
        ):
            return Response(
                {"error": f"Cannot start job with status '{job.status}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        job.status = TranslationJob.Status.PAID
        job.save(update_fields=["status"])

        translate_job.delay(str(job.id))

        return Response(JobStatusSerializer(job, context={"request": request}).data)


class JobSkipBlocksView(APIView):
    def patch(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if job.status != TranslationJob.Status.PENDING_PAYMENT:
            return Response(
                {"error": "Can only set skip blocks before payment."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        indices = request.data.get("skip_block_indices", [])
        if not isinstance(indices, list):
            return Response(
                {"error": "skip_block_indices must be a list."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            job.skip_block_indices = [int(i) for i in indices]
        except (TypeError, ValueError):
            return Response(
                {"error": "All indices must be integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        job.save(update_fields=["skip_block_indices"])
        return Response({"skip_block_indices": job.skip_block_indices})


class JobDownloadView(APIView):
    def get(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

        if job.status != TranslationJob.Status.DONE:
            return Response({"error": "Translation not ready."}, status=status.HTTP_400_BAD_REQUEST)

        if not job.output_file:
            return Response({"error": "Output file missing."}, status=status.HTTP_404_NOT_FOUND)

        return FileResponse(
            job.output_file.open("rb"),
            as_attachment=True,
            filename=job.output_file.name.split("/")[-1],
        )
