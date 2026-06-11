import hashlib
import hmac
import json
import time
from django.conf import settings
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as http_status

from jobs.models import TranslationJob
from jobs.tasks import translate_job
from .models import PromoCode


def _hmac_md5(secret: str, data: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        data.encode("utf-8"),
        hashlib.md5,
    ).hexdigest()


class CreateWayForPayView(APIView):
    def post(self, request, job_id):
        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Job not found."}, status=http_status.HTTP_404_NOT_FOUND)

        if job.status != TranslationJob.Status.PENDING_PAYMENT:
            return Response({"error": "Job is not awaiting payment."}, status=http_status.HTTP_400_BAD_REQUEST)

        merchant_account = settings.WAYFORPAY_MERCHANT_ACCOUNT
        merchant_domain = settings.WAYFORPAY_MERCHANT_DOMAIN
        order_reference = str(job.id)
        order_date = int(time.time())
        amount = f"{job.price_cents / 100:.2f}"
        currency = "EUR"
        product_name = "Переклад PDF"
        product_count = "1"
        product_price = amount

        sig_parts = ";".join([
            merchant_account, merchant_domain,
            order_reference, str(order_date),
            amount, currency,
            product_name, product_count, product_price,
        ])
        signature = _hmac_md5(settings.WAYFORPAY_SECRET_KEY, sig_parts)

        job.payment_ref = order_reference
        job.save(update_fields=["payment_ref"])

        return Response({
            "merchantAccount": merchant_account,
            "merchantDomainName": merchant_domain,
            "orderReference": order_reference,
            "orderDate": order_date,
            "amount": amount,
            "currency": currency,
            "productName": [product_name],
            "productCount": [product_count],
            "productPrice": [product_price],
            "merchantSignature": signature,
            "returnUrl": f"{settings.SITE_URL}/job/{job_id}/?payment=success",
            "serviceUrl": f"{settings.SITE_URL}/api/billing/webhook/",
            "language": "UA",
            "defaultPaymentSystem": "card",
        })


class ApplyPromoView(APIView):
    def post(self, request, job_id):
        code = request.data.get("code", "").strip().upper()
        if not code:
            return Response({"error": "Введіть промокод."}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            job = TranslationJob.objects.get(id=job_id)
        except TranslationJob.DoesNotExist:
            return Response({"error": "Завдання не знайдено."}, status=http_status.HTTP_404_NOT_FOUND)

        if job.status != TranslationJob.Status.PENDING_PAYMENT:
            return Response({"error": "Неможливо застосувати промокод."}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            promo = PromoCode.objects.get(code__iexact=code, is_active=True)
        except PromoCode.DoesNotExist:
            return Response({"error": "Промокод не знайдено або неактивний."}, status=http_status.HTTP_404_NOT_FOUND)

        if promo.max_uses is not None and promo.use_count >= promo.max_uses:
            return Response({"error": "Промокод вичерпано."}, status=http_status.HTTP_400_BAD_REQUEST)

        promo.use_count += 1
        promo.save(update_fields=["use_count"])

        if promo.discount_type == PromoCode.DiscountType.FREE:
            job.promo_code = promo
            job.status = TranslationJob.Status.PAID
            job.paid_at = timezone.now()
            job.save()
            translate_job.delay(str(job.id))
            return Response({"discount_type": "free"})

        discounted = int(job.price_cents * (1 - promo.discount_percent / 100))
        job.promo_code = promo
        job.price_cents = max(discounted, 0)
        job.save(update_fields=["promo_code", "price_cents"])
        return Response({
            "discount_type": "percent",
            "discount_percent": promo.discount_percent,
            "final_price_cents": job.price_cents,
        })


@method_decorator(csrf_exempt, name="dispatch")
class WayForPayWebhookView(APIView):
    def post(self, request):
        try:
            data = json.loads(request.body)
        except (ValueError, KeyError):
            return Response(status=http_status.HTTP_400_BAD_REQUEST)

        sig_parts = ";".join([
            str(data.get("merchantAccount", "")),
            str(data.get("orderReference", "")),
            str(data.get("amount", "")),
            str(data.get("currency", "")),
            str(data.get("authCode", "")),
            str(data.get("cardPan", "")),
            str(data.get("transactionStatus", "")),
            str(data.get("reasonCode", "")),
        ])
        expected = _hmac_md5(settings.WAYFORPAY_SECRET_KEY, sig_parts)
        if data.get("merchantSignature") != expected:
            return Response(status=http_status.HTTP_400_BAD_REQUEST)

        if data.get("transactionStatus") == "Approved":
            order_reference = str(data.get("orderReference", ""))
            try:
                job = TranslationJob.objects.get(id=order_reference)
                if job.status == TranslationJob.Status.PENDING_PAYMENT:
                    job.status = TranslationJob.Status.PAID
                    job.paid_at = timezone.now()
                    job.save()
                    translate_job.delay(str(job.id))
            except TranslationJob.DoesNotExist:
                pass

        now = int(time.time())
        order_reference = str(data.get("orderReference", ""))
        resp_sig = _hmac_md5(
            settings.WAYFORPAY_SECRET_KEY,
            f"{order_reference};accept;{now}",
        )
        return Response({
            "orderReference": order_reference,
            "status": "accept",
            "time": now,
            "signature": resp_sig,
        })
