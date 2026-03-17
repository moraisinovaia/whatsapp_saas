import logging
import os

import requests
from django.utils import timezone

from audit.models import WebhookEvent
from whatsapp.models import Contact, Conversation, Message, WhatsAppAccount

logger = logging.getLogger(__name__)

N8N_WEBHOOK_URL = os.getenv(
    'N8N_WEBHOOK_URL',
    'http://n8n:5678/webhook/process-inbound-event',
)

N8N_INTERNAL_GATEWAY_TOKEN = os.getenv(
    'N8N_INTERNAL_GATEWAY_TOKEN',
    'processor_token_2026',
)


def get_or_create_contact(
    *,
    company,
    whatsapp_id: str,
    phone: str,
    name: str = '',
) -> Contact:
    contact, created = Contact.objects.get_or_create(
        company=company,
        whatsapp_id=whatsapp_id,
        defaults={
            'phone': phone,
            'name': name or '',
        },
    )

    updated = False

    if phone and contact.phone != phone:
        contact.phone = phone
        updated = True

    if name and contact.name != name:
        contact.name = name
        updated = True

    if updated:
        contact.save(update_fields=['phone', 'name', 'updated_at'])

    return contact


def get_or_create_open_conversation(
    *,
    company,
    contact: Contact,
    whatsapp_account: WhatsAppAccount | None = None,
    source: str = 'whatsapp',
) -> Conversation:
    conversation = (
        Conversation.objects
        .filter(
            company=company,
            contact=contact,
            status__in=['open', 'pending'],
        )
        .order_by('-last_message_at', '-created_at')
        .first()
    )

    if conversation:
        updated = False

        if whatsapp_account and conversation.whatsapp_account_id != whatsapp_account.id:
            conversation.whatsapp_account = whatsapp_account
            updated = True

        if conversation.source != source:
            conversation.source = source
            updated = True

        if updated:
            conversation.save(update_fields=['whatsapp_account', 'source', 'updated_at'])

        return conversation

    return Conversation.objects.create(
        company=company,
        contact=contact,
        whatsapp_account=whatsapp_account,
        status='open',
        mode='bot',
        source=source,
        last_message_at=timezone.now(),
    )


def register_inbound_message(
    *,
    company,
    whatsapp_id: str,
    phone: str,
    content: str = '',
    name: str = '',
    provider_message_id: str | None = None,
    raw_payload_json: dict | None = None,
    message_type: str = 'text',
    whatsapp_account: WhatsAppAccount | None = None,
    source: str = 'whatsapp',
) -> tuple[Contact, Conversation, Message]:
    contact = get_or_create_contact(
        company=company,
        whatsapp_id=whatsapp_id,
        phone=phone,
        name=name,
    )

    conversation = get_or_create_open_conversation(
        company=company,
        contact=contact,
        whatsapp_account=whatsapp_account,
        source=source,
    )

    message = Message.objects.create(
        company=company,
        conversation=conversation,
        contact=contact,
        direction='inbound',
        sender_type='customer',
        source=source,
        message_type=message_type,
        provider_message_id=provider_message_id,
        content=content or '',
        status='received',
        raw_payload_json=raw_payload_json or {},
    )

    conversation.last_message_at = message.created_at
    if conversation.status == 'closed':
        conversation.status = 'open'
    conversation.save(update_fields=['last_message_at', 'status', 'updated_at'])

    # Cria WebhookEvent e notifica o n8n
    webhook_event, _ = WebhookEvent.objects.get_or_create(
        source='django_whatsapp',
        external_event_id=str(message.id),
        defaults={
            'company': company,
            'event_type': 'whatsapp_inbound_message',
            'payload_json': {
                'message_id': message.id,
                'conversation_id': conversation.id,
                'contact_id': contact.id,
                'direction': message.direction,
                'message_type': message.message_type,
                'provider_message_id': message.provider_message_id,
            },
            'processed': False,
        },
    )

    notify_n8n(
        company=company,
        webhook_event=webhook_event,
    )

    return contact, conversation, message


def register_outbound_message(
    *,
    company,
    conversation: Conversation,
    contact: Contact,
    content: str = '',
    provider_message_id: str | None = None,
    raw_payload_json: dict | None = None,
    message_type: str = 'text',
    source: str = 'n8n',
    sender_type: str = 'bot',
    status: str = 'sent',
) -> Message:
    message = Message.objects.create(
        company=company,
        conversation=conversation,
        contact=contact,
        direction='outbound',
        sender_type=sender_type,
        source=source,
        message_type=message_type,
        provider_message_id=provider_message_id,
        content=content or '',
        status=status,
        raw_payload_json=raw_payload_json or {},
    )

    conversation.last_message_at = message.created_at
    if conversation.status == 'closed':
        conversation.status = 'open'
    conversation.save(update_fields=['last_message_at', 'status', 'updated_at'])

    return message


def notify_n8n(*, company, webhook_event):
    """
    Notifica o Fluxo 04 (Processador) com o event_id real.
    O Fluxo 04 busca o evento no Django e processa.
    """
    if not N8N_WEBHOOK_URL:
        logger.error('N8N_WEBHOOK_URL não configurada')
        return

    payload = {
        'event_id': webhook_event.id,
        'company_id': company.id,
    }

    headers = {
        'x-internal-token': N8N_INTERNAL_GATEWAY_TOKEN,
        'Content-Type': 'application/json',
    }

    try:
        response = requests.post(
            N8N_WEBHOOK_URL,
            json=payload,
            headers=headers,
            timeout=5,
        )
        logger.info(
            'n8n notificado | status=%s company_id=%s event_id=%s',
            response.status_code,
            company.id,
            webhook_event.id,
        )
    except requests.RequestException as e:
        logger.exception(
            'Erro ao notificar n8n | company_id=%s event_id=%s erro=%s',
            company.id,
            webhook_event.id,
            str(e),
        )