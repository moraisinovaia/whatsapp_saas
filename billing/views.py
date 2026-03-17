import json
import logging
import os
from datetime import date
from decimal import Decimal

import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from audit.models import WebhookEvent
from whatsapp.models import Contact

from .models import Charge
from .services import AsaasServiceError, AsaasValidationError, create_charge

logger = logging.getLogger(__name__)

N8N_BILLING_STATUS_WEBHOOK_URL = os.getenv(
    'N8N_BILLING_STATUS_WEBHOOK_URL',
    'http://n8n:5678/webhook/process-billing-status',
)

N8N_BILLING_STATUS_TOKEN = os.getenv(
    'N8N_BILLING_STATUS_TOKEN',
    'billing_status_token_2026',
)


def notify_n8n_billing_status(*, charge: Charge, webhook_event: WebhookEvent) -> None:
    """
    Notifica o Fluxo 06 no n8n sobre mudança relevante de status da cobrança.
    """
    payload = {
        'event_id': webhook_event.id,
        'company_id': charge.company_id,
        'charge_id': charge.id,
        'contact_id': charge.contact_id,
        'charge_status': charge.status,
    }

    headers = {
        'Content-Type': 'application/json',
        'x-internal-token': N8N_BILLING_STATUS_TOKEN,
    }

    try:
        response = requests.post(
            N8N_BILLING_STATUS_WEBHOOK_URL,
            json=payload,
            headers=headers,
            timeout=5,
        )
        logger.info(
            'n8n billing status notificado | status_code=%s charge_id=%s event_id=%s',
            response.status_code,
            charge.id,
            webhook_event.id,
        )
    except requests.RequestException as e:
        logger.exception(
            'Erro ao notificar n8n billing status | charge_id=%s event_id=%s erro=%s',
            charge.id,
            webhook_event.id,
            str(e),
        )


@csrf_exempt
@require_http_methods(["POST"])
def create_charge_view(request):
    """
    Endpoint interno para criar cobrança via Django.
    O n8n chama este endpoint, e o Django:
    - valida empresa
    - busca contato
    - cria cobrança no Asaas
    - salva Charge localmente
    """
    company_id = request.headers.get('X-Company-Id')
    if not company_id:
        return JsonResponse(
            {'status': 'invalid', 'reason': 'X-Company-Id ausente'},
            status=400,
        )

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse(
            {'status': 'invalid', 'reason': 'JSON inválido'},
            status=400,
        )

    contact_id = payload.get('contact_id')
    description = payload.get('description')
    amount = payload.get('amount')
    due_date = payload.get('due_date')
    billing_type = payload.get('billing_type', 'PIX')

    if not all([contact_id, description, amount, due_date]):
        return JsonResponse(
            {
                'status': 'invalid',
                'reason': 'contact_id, description, amount e due_date são obrigatórios',
            },
            status=400,
        )

    try:
        contact = Contact.objects.get(id=contact_id, company_id=company_id)
    except Contact.DoesNotExist:
        return JsonResponse(
            {'status': 'not_found', 'reason': 'Contato não encontrado'},
            status=404,
        )

    try:
        parsed_due_date = due_date if hasattr(due_date, 'strftime') else date.fromisoformat(due_date)

        charge = create_charge(
            contact=contact,
            description=description,
            amount=Decimal(str(amount)),
            due_date=parsed_due_date,
            billing_type=billing_type,
        )
    except ValueError:
        return JsonResponse(
            {'status': 'invalid', 'reason': 'due_date deve estar no formato YYYY-MM-DD'},
            status=400,
        )
    except AsaasValidationError as e:
        return JsonResponse(
            {'status': 'validation_error', 'reason': str(e)},
            status=400,
        )
    except AsaasServiceError as e:
        logger.error('Erro de serviço Asaas ao criar cobrança: %s', e)
        return JsonResponse(
            {'status': 'unavailable', 'reason': str(e)},
            status=503,
        )
    except Exception as e:
        logger.exception('Erro inesperado ao criar cobrança')
        return JsonResponse(
            {'status': 'error', 'reason': str(e)},
            status=500,
        )

    return JsonResponse(
        {
            'status': 'ok',
            'charge_id': charge.id,
            'external_id': charge.external_id,
            'payment_link': charge.payment_link,
            'invoice_url': charge.invoice_url,
            'charge_status': charge.status,
            'amount': str(charge.amount),
            'due_date': charge.due_date.isoformat(),
            'contact_id': contact.id,
            'company_id': int(company_id),
        },
        status=201,
    )


@csrf_exempt
@require_http_methods(["POST"])
def asaas_webhook(request):
    """
    Recebe webhooks do Asaas com atualizações de pagamento.
    """
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'invalid', 'reason': 'Invalid JSON'}, status=400)

    event_type = payload.get('event', '')

    webhook_event = WebhookEvent.objects.create(
        source='asaas',
        event_type=event_type,
        payload_json=payload,
        processed=False,
    )

    try:
        payment = payload.get('payment', {})
        external_id = payment.get('id', '')

        if not external_id:
            webhook_event.processed = True
            webhook_event.save(update_fields=['processed'])
            return JsonResponse({'status': 'ok'}, status=200)

        charge = Charge.objects.filter(external_id=external_id).first()

        if not charge:
            logger.warning('Cobrança não encontrada: %s', external_id)
            webhook_event.processed = True
            webhook_event.save(update_fields=['processed'])
            return JsonResponse({'status': 'ok'}, status=200)

        webhook_event.company = charge.company
        webhook_event.save(update_fields=['company'])

        status_map = {
            'PAYMENT_RECEIVED': 'received',
            'PAYMENT_CONFIRMED': 'confirmed',
            'PAYMENT_OVERDUE': 'overdue',
            'PAYMENT_DELETED': 'cancelled',
            'PAYMENT_REFUNDED': 'refunded',
            'PAYMENT_UPDATED': charge.status,
            'PAYMENT_CREATED': 'pending',
        }

        new_status = status_map.get(event_type, charge.status)

        if new_status != charge.status:
            charge.status = new_status
            charge.raw_payload_json = payload
            charge.save(update_fields=['status', 'raw_payload_json', 'updated_at'])
            logger.info('Cobrança %s atualizada: %s', external_id, new_status)

            if charge.status in ['received', 'confirmed', 'overdue']:
                notify_n8n_billing_status(
                    charge=charge,
                    webhook_event=webhook_event,
                )

        webhook_event.processed = True
        webhook_event.save(update_fields=['processed'])

        return JsonResponse({'status': 'ok'}, status=200)

    except Exception as e:
        logger.exception('Erro ao processar webhook Asaas')
        webhook_event.error_message = str(e)
        webhook_event.save(update_fields=['error_message'])
        return JsonResponse({'status': 'error'}, status=500)