from django.urls import path
from .views import (
    JobUploadView, JobStatusView, JobDownloadView,
    JobDebugView, JobDebugPdfView, JobHighlightPdfView,
    JobSkipBlocksView, JobStartView,
    TranslateTextFreeView, TextJobCreateView, ImageUploadView,
)

urlpatterns = [
    path("upload", JobUploadView.as_view(), name="job-upload"),
    path("upload-image", ImageUploadView.as_view(), name="job-upload-image"),
    path("translate-text", TranslateTextFreeView.as_view(), name="job-translate-text"),
    path("create-text", TextJobCreateView.as_view(), name="job-create-text"),
    path("<uuid:job_id>", JobStatusView.as_view(), name="job-status"),
    path("<uuid:job_id>/download", JobDownloadView.as_view(), name="job-download"),
    path("<uuid:job_id>/debug", JobDebugView.as_view(), name="job-debug"),
    path("<uuid:job_id>/debug-pdf", JobDebugPdfView.as_view(), name="job-debug-pdf"),
    path("<uuid:job_id>/highlight-pdf", JobHighlightPdfView.as_view(), name="job-highlight-pdf"),
    path("<uuid:job_id>/skip-blocks", JobSkipBlocksView.as_view(), name="job-skip-blocks"),
    path("<uuid:job_id>/start", JobStartView.as_view(), name="job-start"),
]
