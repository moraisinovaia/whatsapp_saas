import json

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from whatsapp.models import WhatsAppAccount, Contact, Conversation, Message
from whatsapp.serializers import (
    WhatsAppSendMessageSerializer,
    MessageContextSerializer,
    RecentMessageSerializer,
)
from whatsapp.services.conversation_service import (
    register_inbound_message,
    register_outbound_message,
)
from whatsapp.services.meta_api import send_whatsapp_text_message


def _get_meta_verify_token() -> str:
    return getattr(settings, 'WHATSAPP_WEBHOOK_VERIFY_TOKEN', '')


def _extract_messages(payload: dict) -> list[dict]:
    results = []

    for entry in payload.get('entry', []):
        for change in entry.get('changes', []):
            value = change.get('value', {})
            metadata = value.get('metadata', {})
            phone_number_id = metadata.get('phone_number_id')

            contacts = value.get('contacts', [])
            messages = value.get('messages', [])

            contact_name = ''
            wa_id = ''
            if contacts:
                contact_name = contacts[0].get('profile', {}).get('name', '') or ''
                wa_id = contacts[0].get('wa_id', '') or ''

            for message in messages:
                message_type = message.get('type', 'text')
                provider_message_id = message.get('id')
                from_number = message.get('from', '') or wa_id

                content = ''
                if message_type == 'text':
                    content = message.get('text', {}).get('body', '') or ''
                else:
                    content = f'[Mensagem {message_type}]'

                results.append({
                    'phone_number_id': phone_number_id,
                    'whatsapp_id': wa_id or from_number,
                    'phone': from_number,
                    'name': contact_name,
                    'provider_message_id': provider_message_id,
                    'message_type': message_type,
                    'content': content,
                    'raw_payload_json': message,
                })

    return results


@csrf_exempt
def whatsapp_webhook(request: HttpRequest):
    if request.method == 'GET':
        mode = request.GET.get('hub.mode')
        token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')

        if mode == 'subscribe' and token == _get_meta_verify_token():
            return HttpResponse(challenge)

        return HttpResponse("Forbidden", status=403)

    if request.method != 'POST':
        return HttpResponse(status=405)

    payload = json.loads(request.body.decode('utf-8'))
    messages_data = _extract_messages(payload)
    processed = []

    for item in messages_data:
        whatsapp_account = WhatsAppAccount.objects.filter(
            phone_number_id=item['phone_number_id'],
            is_active=True
        ).select_related('company').first()

        if not whatsapp_account:
            continue

        company = whatsapp_account.company

        contact, conversation, message = register_inbound_message(
            company=company,
            whatsapp_id=item['whatsapp_id'],
            phone=item['phone'],
            name=item['name'],
            content=item['content'],
            provider_message_id=item['provider_message_id'],
            raw_payload_json=item['raw_payload_json'],
            message_type=item['message_type'],
            whatsapp_account=whatsapp_account,
            source='whatsapp',
        )

        processed.append(message.id)

    return JsonResponse({
        "success": True,
        "processed": processed
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def send_message(request: HttpRequest):
    serializer = WhatsAppSendMessageSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    company_id = serializer.validated_data['company_id']
    contact_id = serializer.validated_data['contact_id']
    message_text = serializer.validated_data['message']

    contact = Contact.objects.filter(
        id=contact_id,
        company_id=company_id,
    ).first()

    if not contact:
        return Response(
            {"detail": "Contato não encontrado para esta empresa."},
            status=status.HTTP_404_NOT_FOUND,
        )

    conversation = (
        Conversation.objects
        .filter(company_id=company_id, contact=contact, status__in=['open', 'pending'])
        .order_by('-last_message_at', '-created_at')
        .first()
    )

    if not conversation:
        return Response(
            {"detail": "Conversa aberta não encontrada para este contato."},
            status=status.HTTP_404_NOT_FOUND,
        )

    whatsapp_account = (
        conversation.whatsapp_account
        or contact.company.whatsapp_accounts.filter(is_active=True).first()
    )

    if not whatsapp_account:
        return Response(
            {"detail": "Conta WhatsApp ativa não encontrada para a empresa."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    phone_number_id = getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', '')
    access_token = getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '')

    if not phone_number_id or not access_token:
        return Response(
            {"detail": "Credenciais do WhatsApp não configuradas."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    provider_response = send_whatsapp_text_message(
        phone_number_id=phone_number_id,
        access_token=access_token,
        to=contact.whatsapp_id,
        message=message_text,
    )

    provider_message_id = None
    if isinstance(provider_response, dict):
        messages = provider_response.get('messages', [])
        if messages and isinstance(messages, list):
            provider_message_id = messages[0].get('id')

    outbound_message = register_outbound_message(
        company=contact.company,
        conversation=conversation,
        contact=contact,
        content=message_text,
        provider_message_id=provider_message_id,
        raw_payload_json=provider_response if isinstance(provider_response, dict) else {},
        message_type='text',
        source='n8n',
        sender_type='bot',
        status='sent' if provider_message_id else 'failed',
    )

    return Response(
        {
            "success": provider_message_id is not None,
            "message_id": outbound_message.id,
            "provider_message_id": provider_message_id,
            "provider_response": provider_response,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def message_context(request: HttpRequest, message_id: int):
    company_id = request.headers.get('X-Company-Id')

    queryset = Message.objects.select_related(
        'company',
        'contact',
        'conversation',
    ).filter(id=message_id)

    if company_id:
        queryset = queryset.filter(company_id=company_id)

    message = queryset.first()

    if not message:
        return Response(
            {"detail": "Mensagem não encontrada."},
            status=status.HTTP_404_NOT_FOUND,
        )

    serializer = MessageContextSerializer(message)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def recent_conversation_messages(request: HttpRequest, conversation_id: int):
    company_id = request.headers.get('X-Company-Id')

    queryset = Message.objects.filter(
        conversation_id=conversation_id,
    )

    if company_id:
        queryset = queryset.filter(company_id=company_id)

    queryset = queryset.order_by('-created_at')[:20]
    queryset = sorted(queryset, key=lambda m: m.created_at)

    serializer = RecentMessageSerializer(queryset, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)