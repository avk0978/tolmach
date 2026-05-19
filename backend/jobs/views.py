from django.conf import settings
from django.http import FileResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser

from .models import TranslationJob
from .serializers import JobUploadSerializer, JobStatusSerializer
from .tasks import analyze_job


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
