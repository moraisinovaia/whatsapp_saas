from django.core.management.base import BaseCommand

from companies.models import Company
from whatsapp.models import Contact
from automations.models import MessageTemplate, AgentConfig
from billing.models import AsaasCustomer, Charge
from datetime import date, timedelta


class Command(BaseCommand):
    help = 'Popula o banco com dados fictícios da PetVida'

    def handle(self, *args, **options):

        # 1. Empresa
        company, created = Company.objects.get_or_create(
            slug='petvida',
            defaults={
                'name': 'PetVida',
                'cnpj': '12.345.678/0001-90',
                'is_active': True,
            }
        )
        self.stdout.write(f'Empresa: {company.name} (ID: {company.id}) | Nova: {created}')

        # 2. Contatos
        contatos_data = [
            {'name': 'Marina Silva', 'phone': '5511987654321', 'whatsapp_id': '5511987654321'},
            {'name': 'Carlos Mendes', 'phone': '5511912345678', 'whatsapp_id': '5511912345678'},
            {'name': 'Ana Beatriz', 'phone': '5521998761234', 'whatsapp_id': '5521998761234'},
            {'name': 'Roberto Alves', 'phone': '5511976543210', 'whatsapp_id': '5511976543210'},
            {'name': 'Juliana Costa', 'phone': '5531987650000', 'whatsapp_id': '5531987650000'},
        ]

        contatos = {}
        for data in contatos_data:
            contact, created = Contact.objects.get_or_create(
                company=company,
                whatsapp_id=data['whatsapp_id'],
                defaults=data,
            )
            contatos[data['name']] = contact
            self.stdout.write(f'  Contato: {contact.name} | Novo: {created}')

        # 3. Templates
        templates_data = [
            {
                'slug': 'welcome_new_lead',
                'name': 'Boas-vindas (Novo Lead)',
                'template_type': 'welcome',
                'content': 'Olá {{nome}}! 🐾 Bem-vindo(a) à PetVida!\n\nSomos o plano de saúde que o(a) {{pet_nome}} merece.\n\nEscolha uma opção:\n1️⃣ Conhecer nossos planos\n2️⃣ Falar com um atendente\n3️⃣ Já sou cliente',
            },
            {
                'slug': 'menu_planos',
                'name': 'Menu de Planos',
                'template_type': 'custom',
                'content': '📋 Nossos planos para {{pet_nome}}:\n\n🟢 *Essencial* — R$ 89,90/mês\nConsultas + vacinas básicas\n\n🔵 *Completo* — R$ 149,90/mês\nEssencial + exames + emergência 24h\n\n🟡 *Premium* — R$ 249,90/mês\nTudo incluso + cirurgias + internação\n\nDigite 1, 2 ou 3 para assinar!',
            },
            {
                'slug': 'billing_created',
                'name': 'Cobrança Gerada',
                'template_type': 'billing',
                'content': '✅ {{nome}}, seu plano *{{plano}}* foi ativado!\n\n💳 Valor: R$ {{valor}}/mês\n🔗 Link de pagamento: {{link_pagamento}}\n📅 Vencimento: dia {{dia_vencimento}} de cada mês\n\nPague via PIX para liberação imediata!',
            },
            {
                'slug': 'payment_confirmed',
                'name': 'Pagamento Confirmado',
                'template_type': 'confirmation',
                'content': '🎉 Pagamento confirmado, {{nome}}!\n\nRecebemos R$ {{valor}} referente ao plano *{{plano}}*.\n\nO(a) {{pet_nome}} está protegido(a)! 💕\n\nPrecisa de algo mais?\n1️⃣ Agendar consulta\n2️⃣ Ver cobertura do plano\n3️⃣ Falar com atendente',
            },
            {
                'slug': 'payment_overdue',
                'name': 'Cobrança Vencida',
                'template_type': 'billing',
                'content': '⚠️ {{nome}}, notamos que a mensalidade de {{mes_referencia}} ainda está pendente.\n\n💳 Valor: R$ {{valor}}\n🔗 Pague aqui: {{link_pagamento}}\n\nEvite a suspensão do plano do(a) {{pet_nome}}.\n\nPrecisa de ajuda? Digite *AJUDA*.',
            },
            {
                'slug': 'handoff_human',
                'name': 'Transferência para Humano',
                'template_type': 'custom',
                'content': '👤 {{nome}}, vou te transferir para um de nossos atendentes.\n\nTempo estimado de espera: {{tempo_espera}} minutos.\nNosso horário: Seg-Sex, 8h às 18h.\n\nEnquanto isso, posso ajudar com algo rápido?\n1️⃣ 2ª via de boleto\n2️⃣ Status do meu plano\n3️⃣ Aguardar atendente',
            },
            {
                'slug': 'vaccine_reminder',
                'name': 'Lembrete de Vacina',
                'template_type': 'reminder',
                'content': '💉 Lembrete PetVida!\n\n{{pet_nome}} tem vacina {{tipo_vacina}} marcada para {{data_vacina}}.\n\nClínica: {{clinica_nome}}\nEndereço: {{clinica_endereco}}\n\n1️⃣ Confirmar\n2️⃣ Reagendar\n3️⃣ Cancelar',
            },
        ]

        for data in templates_data:
            template, created = MessageTemplate.objects.get_or_create(
                company=company,
                slug=data['slug'],
                defaults=data,
            )
            self.stdout.write(f'  Template: {template.slug} | Novo: {created}')

        # 4. AgentConfig
        agent, created = AgentConfig.objects.get_or_create(
            company=company,
            defaults={
                'agent_name': 'PetVida Bot',
                'tone_of_voice': 'Amigável e carinhoso com os pets',
                'prompt_base': 'Você é o assistente da PetVida, um plano de saúde pet. Seja simpático, use emojis de animais, e sempre priorize o bem-estar do pet. Quando não souber responder, transfira para um atendente humano.',
                'transfer_to_human_enabled': True,
                'handoff_message': 'Vou te transferir para um de nossos atendentes. Aguarde um momento! 🐾',
                'out_of_hours_message': 'Nosso horário de atendimento é Seg-Sex, 8h às 18h. Deixe sua mensagem que retornaremos assim que possível! 🐕',
                'is_active': True,
            }
        )
        self.stdout.write(f'  AgentConfig: {agent.agent_name} | Novo: {created}')

        # 5. Clientes Asaas (3 contatos com conta)
        asaas_data = [
            {'contact': contatos['Marina Silva'], 'asaas_customer_id': 'cus_000001abc'},
            {'contact': contatos['Carlos Mendes'], 'asaas_customer_id': 'cus_000002def'},
            {'contact': contatos['Ana Beatriz'], 'asaas_customer_id': 'cus_000003ghi'},
        ]

        asaas_customers = {}
        for data in asaas_data:
            customer, created = AsaasCustomer.objects.get_or_create(
                asaas_customer_id=data['asaas_customer_id'],
                defaults={
                    'company': company,
                    'contact': data['contact'],
                }
            )
            asaas_customers[data['contact'].name] = customer
            self.stdout.write(f'  Asaas Customer: {data["contact"].name} | Novo: {created}')

        # 6. Cobranças
        hoje = date.today()
        cobrancas_data = [
            {
                'contact': contatos['Marina Silva'],
                'asaas_customer': asaas_customers['Marina Silva'],
                'external_id': 'pay_premium_marina_001',
                'description': 'PetVida Premium - Thor (Golden)',
                'amount': 249.90,
                'due_date': hoje + timedelta(days=15),
                'status': 'confirmed',
                'payment_link': 'https://sandbox.asaas.com/pay/marina001',
            },
            {
                'contact': contatos['Carlos Mendes'],
                'asaas_customer': asaas_customers['Carlos Mendes'],
                'external_id': 'pay_essencial_carlos_001',
                'description': 'PetVida Essencial - Mimi (Gata)',
                'amount': 89.90,
                'due_date': hoje + timedelta(days=10),
                'status': 'pending',
                'payment_link': 'https://sandbox.asaas.com/pay/carlos001',
            },
            {
                'contact': contatos['Ana Beatriz'],
                'asaas_customer': asaas_customers['Ana Beatriz'],
                'external_id': 'pay_completo_ana_001',
                'description': 'PetVida Completo - Bob (Bulldog)',
                'amount': 149.90,
                'due_date': hoje - timedelta(days=5),
                'status': 'overdue',
                'payment_link': 'https://sandbox.asaas.com/pay/ana001',
            },
        ]

        for data in cobrancas_data:
            charge, created = Charge.objects.get_or_create(
                external_id=data['external_id'],
                defaults={
                    'company': company,
                    **data,
                }
            )
            self.stdout.write(f'  Cobranca: {data["description"]} ({data["status"]}) | Nova: {created}')

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=== PetVida seed completo! ==='))
        self.stdout.write(f'Company ID: {company.id} (use no header X-Company-Id)')