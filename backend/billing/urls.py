from django.urls import path
from .views import CreateWayForPayView, WayForPayWebhookView, ApplyPromoView

urlpatterns = [
    path("pay/<uuid:job_id>", CreateWayForPayView.as_view(), name="create-payment"),
    path("apply-promo/<uuid:job_id>", ApplyPromoView.as_view(), name="apply-promo"),
    path("webhook", WayForPayWebhookView.as_view(), name="wayforpay-webhook"),
]
