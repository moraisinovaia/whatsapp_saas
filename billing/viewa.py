import json
import logging

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from audit.models import WebhookEvent
from .models import Charge

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["POST"])
def asaas_webhook(request):
    """
    Recebe webhooks do Asaas com atualizações de pagamento.
    """
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    event_type = payload.get('event', '')

    # Salva o evento bruto
    webhook_event = WebhookEvent.objects.create(
        source='asaas',
        event_type=event_type,
        payload_json=payload,
    )

    try:
        payment = payload.get('payment', {})
        external_id = payment.get('id', '')

        if not external_id:
            webhook_event.processed = True
            webhook_event.save(update_fields=['processed'])
            return JsonResponse({'status': 'ok'}, status=200)

        # Busca a cobrança no banco
        charge = Charge.objects.filter(external_id=external_id).first()

        if not charge:
            logger.warning(f'Cobrança não encontrada: {external_id}')
            webhook_event.processed = True
            webhook_event.save(update_fields=['processed'])
            return JsonResponse({'status': 'ok'}, status=200)

        # Atualiza a empresa no webhook_event
        webhook_event.company = charge.company
        webhook_event.save(update_fields=['company'])

        # Mapeia os eventos do Asaas para status internos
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
            logger.info(f'Cobrança {external_id} atualizada: {new_status}')

        webhook_event.processed = True
        webhook_event.save(update_fields=['processed'])

    except Exception as e:
        logger.error(f'Erro ao processar webhook Asaas: {e}')
        webhook_event.error_message = str(e)
        webhook_event.save(update_fields=['error_message'])

    return JsonResponse({'status': 'ok'}, status=200)