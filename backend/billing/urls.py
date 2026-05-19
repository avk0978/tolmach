from django.urls import path
from .views import CreateWayForPayView, WayForPayWebhookView

urlpatterns = [
    path("pay/<uuid:job_id>/", CreateWayForPayView.as_view(), name="create-payment"),
    path("webhook/", WayForPayWebhookView.as_view(), name="wayforpay-webhook"),
]
