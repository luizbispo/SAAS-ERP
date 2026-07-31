"""Integração com Stripe Billing (modo teste).

Desenhado para ser "plugável": se STRIPE_API_KEY não estiver configurada
(ex.: ambiente de dev sem conta Stripe ainda), as funções abaixo são
no-ops e a Invoice segue funcionando 100% localmente. Quando a chave
existir, a fatura é espelhada no Stripe automaticamente.
"""

import logging

import stripe
from django.conf import settings

logger = logging.getLogger(__name__)


def stripe_enabled() -> bool:
    return bool(settings.STRIPE_API_KEY)


def create_stripe_invoice(invoice) -> None:
    """Cria (ou tenta criar) a fatura correspondente no Stripe.

    Silencia falhas de rede/API (loga o erro) para não travar o fluxo do
    usuário só porque o Stripe está fora do ar ou mal configurado — a
    fatura já existe no nosso sistema de qualquer forma.
    """
    if not stripe_enabled():
        logger.info("Stripe desabilitado (STRIPE_API_KEY ausente); pulando sincronização.")
        return

    stripe.api_key = settings.STRIPE_API_KEY

    try:
        project = invoice.budget.project
        client = invoice.budget.project.client

        customer_id = None
        if client is not None:
            customers = stripe.Customer.list(email=client.email, limit=1)
            if customers.data:
                customer_id = customers.data[0].id
            else:
                customer_id = stripe.Customer.create(
                    email=client.email, name=client.full_name
                ).id

        stripe_invoice = stripe.Invoice.create(
            customer=customer_id,
            currency=invoice.currency.lower(),
            auto_advance=False,
            metadata={"project": project.name, "invoice_id": str(invoice.pk)},
        )
        stripe.InvoiceItem.create(
            customer=customer_id,
            invoice=stripe_invoice.id,
            amount=int(invoice.amount * 100),
            currency=invoice.currency.lower(),
            description=f"Fatura referente ao projeto {project.name}",
        )
        finalized = stripe.Invoice.finalize_invoice(stripe_invoice.id)

        invoice.stripe_invoice_id = finalized.id
        invoice.stripe_hosted_invoice_url = finalized.hosted_invoice_url or ""
        invoice.save(update_fields=["stripe_invoice_id", "stripe_hosted_invoice_url"])
    except Exception:  # noqa: BLE001 - integração externa, nunca deve derrubar a request
        logger.exception("Falha ao sincronizar fatura #%s com o Stripe", invoice.pk)
