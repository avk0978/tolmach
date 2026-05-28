from django.urls import path
from .views import (
    JobUploadView, JobStatusView, JobDownloadView,
    JobDebugView, JobDebugPdfView, JobHighlightPdfView,
)

urlpatterns = [
    path("upload", JobUploadView.as_view(), name="job-upload"),
    path("<uuid:job_id>", JobStatusView.as_view(), name="job-status"),
    path("<uuid:job_id>/download", JobDownloadView.as_view(), name="job-download"),
    path("<uuid:job_id>/debug", JobDebugView.as_view(), name="job-debug"),
    path("<uuid:job_id>/debug-pdf", JobDebugPdfView.as_view(), name="job-debug-pdf"),
    path("<uuid:job_id>/highlight-pdf", JobHighlightPdfView.as_view(), name="job-highlight-pdf"),
]
