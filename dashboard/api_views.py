from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from automations.models import AgentConfig
from whatsapp.services.conversation_service import register_inbound_message


@login_required
def agent_config_api(request):
    company = request.company

    if not company:
        return JsonResponse({"error": "company_not_found"}, status=404)

    agent = AgentConfig.objects.filter(company=company).first()

    if not agent:
        return JsonResponse({"error": "agent_not_configured"}, status=404)

    data = {
        "company_id": company.id,
        "company_name": company.name,
        "agent_name": agent.agent_name,
        "tone_of_voice": agent.tone_of_voice,
        "prompt_base": agent.prompt_base,
        "handoff_message": agent.handoff_message,
        "out_of_hours_message": agent.out_of_hours_message,
        "transfer_to_human_enabled": agent.transfer_to_human_enabled,
        "is_active": agent.is_active,
    }

    return JsonResponse(data)


@login_required
def conversation_test_api(request):
    company = request.company

    if not company:
        return JsonResponse({"error": "company_not_found"}, status=404)

    contact, conversation, message = register_inbound_message(
        company=company,
        whatsapp_id='test-user-001',
        phone='5587999999999',
        name='Contato Teste',
        content='Mensagem de teste do fluxo interno.',
        provider_message_id='test-message-001',
        raw_payload_json={
            "source": "manual_test",
            "description": "Teste interno da conversa",
        },
        message_type='text',
        source='whatsapp',
    )

    return JsonResponse({
        "success": True,
        "contact_id": contact.id,
        "conversation_id": conversation.id,
        "message_id": message.id,
        "conversation_status": conversation.status,
        "conversation_mode": conversation.mode,
        "contact_name": contact.name,
        "content": message.content,
    })