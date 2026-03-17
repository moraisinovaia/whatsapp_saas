from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from automations.models import AgentConfig, MessageTemplate
from billing.models import Charge
from whatsapp.models import Contact, Conversation, Message


@login_required
def dashboard_home(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    context = {
        'company': company,
        'total_contacts': Contact.objects.filter(company=company).count(),
        'total_conversations': Conversation.objects.filter(company=company).count(),
        'total_messages': Message.objects.filter(company=company).count(),
        'total_charges': Charge.objects.filter(company=company).count(),
        'templates_count': MessageTemplate.objects.filter(company=company, is_active=True).count(),
        'recent_messages': Message.objects.filter(company=company).order_by('-created_at')[:5],
        'recent_charges': Charge.objects.filter(company=company).order_by('-created_at')[:5],
    }
    return render(request, 'dashboard/home.html', context)


@login_required
def template_list(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    templates = MessageTemplate.objects.filter(company=company).order_by('-updated_at')
    context = {
        'company': company,
        'templates': templates,
    }
    return render(request, 'dashboard/template_list.html', context)


@login_required
def template_edit(request, pk):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    template = get_object_or_404(MessageTemplate, pk=pk, company=company)

    if request.method == 'POST':
        template.name = request.POST.get('name', template.name)
        template.content = request.POST.get('content', template.content)
        template.is_active = request.POST.get('is_active') == 'on'
        template.save()

        messages.success(request, 'Template atualizado com sucesso!')
        return redirect('dashboard:template_list')

    context = {
        'company': company,
        'template': template,
    }
    return render(request, 'dashboard/template_edit.html', context)


@login_required
def template_create(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    if request.method == 'POST':
        name = request.POST.get('name', '')
        content = request.POST.get('content', '')
        template_type = request.POST.get('template_type', 'custom')
        slug = name.lower().replace(' ', '-')

        MessageTemplate.objects.create(
            company=company,
            name=name,
            slug=slug,
            template_type=template_type,
            content=content,
            is_active=True,
        )

        messages.success(request, 'Template criado com sucesso!')
        return redirect('dashboard:template_list')

    context = {
        'company': company,
        'type_choices': MessageTemplate.TYPE_CHOICES,
    }
    return render(request, 'dashboard/template_create.html', context)


@login_required
def contact_list(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    contacts = Contact.objects.filter(company=company).order_by('-created_at')

    context = {
        'company': company,
        'contacts': contacts,
    }
    return render(request, 'dashboard/contact_list.html', context)


@login_required
def charge_list(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    charges = Charge.objects.filter(company=company).order_by('-created_at')

    context = {
        'company': company,
        'charges': charges,
    }
    return render(request, 'dashboard/charge_list.html', context)


@login_required
def integrations_view(request) -> HttpResponse:
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    whatsapp_account = company.whatsapp_accounts.filter(is_active=True).first()
    asaas_customer_count = company.asaas_customers.count()
    last_webhook = company.webhook_events.order_by('-created_at').first()

    context = {
        'company': company,
        'whatsapp_account': whatsapp_account,
        'asaas_customer_count': asaas_customer_count,
        'last_webhook': last_webhook,
        'n8n_status': 'Pronto',
    }
    return render(request, 'dashboard/integrations.html', context)


@login_required
def agent_config_view(request):
    company = request.company
    if not company:
        return render(request, 'dashboard/no_company.html')

    agent_config, _ = AgentConfig.objects.get_or_create(
        company=company,
        defaults={
            'agent_name': 'Assistente',
            'tone_of_voice': 'Profissional e cordial',
            'prompt_base': '',
            'transfer_to_human_enabled': True,
            'handoff_message': 'Vou encaminhar você para um atendente humano.',
            'out_of_hours_message': 'No momento estamos fora do horário de atendimento. Retornaremos assim que possível.',
            'is_active': True,
        }
    )

    if request.method == 'POST':
        agent_config.agent_name = request.POST.get('agent_name', agent_config.agent_name)
        agent_config.tone_of_voice = request.POST.get('tone_of_voice', agent_config.tone_of_voice)
        agent_config.prompt_base = request.POST.get('prompt_base', agent_config.prompt_base)
        agent_config.transfer_to_human_enabled = request.POST.get('transfer_to_human_enabled') == 'on'
        agent_config.handoff_message = request.POST.get('handoff_message', agent_config.handoff_message)
        agent_config.out_of_hours_message = request.POST.get('out_of_hours_message', agent_config.out_of_hours_message)
        agent_config.is_active = request.POST.get('is_active') == 'on'
        agent_config.save()

        messages.success(request, 'Configuração do agente atualizada com sucesso!')
        return redirect('dashboard:agent_config')

    context = {
        'company': company,
        'agent_config': agent_config,
        'templates_count': MessageTemplate.objects.filter(company=company, is_active=True).count(),
    }
    return render(request, 'dashboard/agent_config.html', context)
