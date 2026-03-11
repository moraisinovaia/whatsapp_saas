import json
import logging

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from audit.models import WebhookEvent
from .models import WhatsAppAccount, Contact, Conversation, Message

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    if request.method == 'GET':
        return verify_webhook(request)
    return process_webhook(request)


def verify_webhook(request):
    """
    Verificação do webhook pela Meta.
    A Meta envia um GET com hub.mode, hub.verify_token e hub.challenge.
    Se o token bater, devolve o challenge.
    """
    mode = request.GET.get('hub.mode')
    token = request.GET.get('hub.verify_token')
    challenge = request.GET.get('hub.challenge')

    if mode == 'subscribe' and token:
        # Busca uma conta que tenha esse verify_token
        account = WhatsAppAccount.objects.filter(
            verify_token_ref=token,
            is_active=True,
        ).first()

        if account:
            logger.info(f'Webhook verificado para conta: {account}')
            return HttpResponse(challenge, status=200)

    logger.warning(f'Falha na verificação do webhook. Token: {token}')
    return HttpResponse('Forbidden', status=403)


def process_webhook(request):
    """
    Processa mensagens recebidas do WhatsApp.
    Salva o evento bruto, identifica a empresa, cria contato/conversa e salva a mensagem.
    """
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    # Salva o evento bruto antes de qualquer processamento
    webhook_event = WebhookEvent.objects.create(
        source='whatsapp',
        event_type='incoming',
        payload_json=payload,
    )

    try:
        entry = payload.get('entry', [])
        if not entry:
            return JsonResponse({'status': 'ok'}, status=200)

        for entry_item in entry:
            changes = entry_item.get('changes', [])
            for change in changes:
                value = change.get('value', {})
                metadata = value.get('metadata', {})
                phone_number_id = metadata.get('phone_number_id', '')

                # Identifica a empresa pela conta de WhatsApp
                account = WhatsAppAccount.objects.filter(
                    phone_number_id=phone_number_id,
                    is_active=True,
                ).select_related('company').first()

                if not account:
                    logger.warning(f'Conta não encontrada para phone_number_id: {phone_number_id}')
                    continue

                company = account.company

                # Atualiza o webhook_event com a empresa
                webhook_event.company = company
                webhook_event.save(update_fields=['company'])

                # Processa mensagens recebidas
                messages = value.get('messages', [])
                for msg in messages:
                    _process_inbound_message(company, msg, value)

                # Processa atualizações de status
                statuses = value.get('statuses', [])
                for status_update in statuses:
                    _process_status_update(company, status_update)

        webhook_event.processed = True
        webhook_event.save(update_fields=['processed'])

    except Exception as e:
        logger.error(f'Erro ao processar webhook: {e}')
        webhook_event.error_message = str(e)
        webhook_event.save(update_fields=['error_message'])

    return JsonResponse({'status': 'ok'}, status=200)


def _process_inbound_message(company, msg, value):
    """
    Processa uma mensagem recebida: cria contato, conversa e salva a mensagem.
    """
    from_number = msg.get('from', '')
    wa_id = msg.get('from', '')
    msg_id = msg.get('id', '')
    msg_type = msg.get('type', 'text')
    timestamp = msg.get('timestamp', '')

    # Extrai o nome do contato se disponível
    contacts_info = value.get('contacts', [])
    contact_name = ''
    if contacts_info:
        profile = contacts_info[0].get('profile', {})
        contact_name = profile.get('name', '')

    # Cria ou busca o contato
    contact, created = Contact.objects.get_or_create(
        company=company,
        whatsapp_id=wa_id,
        defaults={
            'name': contact_name,
            'phone': from_number,
        },
    )
    if not created and contact_name and not contact.name:
        contact.name = contact_name
        contact.save(update_fields=['name'])

    # Cria ou busca a conversa
    conversation, _ = Conversation.objects.get_or_create(
        company=company,
        contact=contact,
        status='open',
    )

    # Extrai o conteúdo da mensagem
    content = ''
    if msg_type == 'text':
        content = msg.get('text', {}).get('body', '')
    elif msg_type in ['image', 'document', 'audio', 'video']:
        media_info = msg.get(msg_type, {})
        content = media_info.get('caption', f'[{msg_type}]')
    else:
        content = f'[{msg_type}]'

    # Salva a mensagem
    message = Message.objects.create(
        company=company,
        conversation=conversation,
        contact=contact,
        direction='inbound',
        message_type=msg_type if msg_type in dict(Message.TYPE_CHOICES) else 'text',
        provider_message_id=msg_id,
        content=content,
        status='received',
        raw_payload_json=msg,
    )

    # Atualiza timestamp da conversa
    from django.utils import timezone
    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=['last_message_at'])

    logger.info(f'Mensagem salva: {message.id} de {contact} para {company}')


def _process_status_update(company, status_update):
    """
    Atualiza o status de uma mensagem enviada (sent, delivered, read, failed).
    """
    msg_id = status_update.get('id', '')
    new_status = status_update.get('status', '')

    status_map = {
        'sent': 'sent',
        'delivered': 'delivered',
        'read': 'read',
        'failed': 'failed',
    }

    mapped_status = status_map.get(new_status)
    if not mapped_status or not msg_id:
        return

    updated = Message.objects.filter(
        company=company,
        provider_message_id=msg_id,
    ).update(status=mapped_status)

    if updated:
        logger.info(f'Status atualizado: {msg_id} -> {mapped_status}')