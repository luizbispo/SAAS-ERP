import logging

import stripe
from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Invoice, InvoiceStatus

logger = logging.getLogger(__name__)

# Mapeia eventos do Stripe para o status interno da Invoice.
_EVENT_STATUS_MAP = {
    "invoice.paid": InvoiceStatus.PAID,
    "invoice.payment_failed": InvoiceStatus.OVERDUE,
    "invoice.voided": InvoiceStatus.CANCELED,
    "invoice.marked_uncollectible": InvoiceStatus.OVERDUE,
}


@method_decorator(csrf_exempt, name="dispatch")
class StripeWebhookView(APIView):
    """Endpoint de webhook do Stripe (rota pública, autenticada por assinatura).

    Cada tenant tem sua própria URL de webhook (ex.:
    https://acme.exemplo.com/api/stripe/webhook/), consistente com o
    isolamento por schema do restante do sistema.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")

        if not settings.STRIPE_WEBHOOK_SECRET:
            logger.warning("Webhook do Stripe recebido, mas STRIPE_WEBHOOK_SECRET não configurado.")
            return Response(status=status.HTTP_501_NOT_IMPLEMENTED)

        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except (ValueError, stripe.error.SignatureVerificationError):
            logger.warning("Webhook do Stripe com payload/assinatura inválida.")
            return Response(status=status.HTTP_400_BAD_REQUEST)

        new_status = _EVENT_STATUS_MAP.get(event["type"])
        if new_status is None:
            # Evento que não mapeamos ainda — aceitar (200) para o Stripe não
            # ficar reenviando, mas não fazer nada.
            return Response(status=status.HTTP_200_OK)

        stripe_invoice_id = event["data"]["object"].get("id")
        updated = Invoice.objects.filter(stripe_invoice_id=stripe_invoice_id).update(
            status=new_status
        )
        if not updated:
            logger.info("Webhook recebido para invoice Stripe %s sem correspondência local.", stripe_invoice_id)

        return Response(status=status.HTTP_200_OK)
