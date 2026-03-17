from django.db import models


class MessageTemplate(models.Model):
    TYPE_CHOICES = [
        ('welcome', 'Boas-vindas'),
        ('billing', 'Cobrança'),
        ('reminder', 'Lembrete'),
        ('confirmation', 'Confirmação'),
        ('custom', 'Personalizado'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='message_templates',
        verbose_name='Empresa',
    )
    name = models.CharField('Nome', max_length=255)
    slug = models.SlugField('Slug', max_length=255)
    template_type = models.CharField('Tipo', max_length=20, choices=TYPE_CHOICES, default='custom')
    content = models.TextField('Conteúdo')
    is_active = models.BooleanField('Ativo', default=True)
    version = models.PositiveIntegerField('Versão', default=1)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Template de Mensagem'
        verbose_name_plural = 'Templates de Mensagem'
        unique_together = ['company', 'slug']

    def __str__(self):
        return f'{self.name} ({self.get_template_type_display()})'


class AutomationRule(models.Model):
    TRIGGER_CHOICES = [
        ('message_received', 'Mensagem Recebida'),
        ('payment_confirmed', 'Pagamento Confirmado'),
        ('payment_overdue', 'Pagamento Vencido'),
        ('contact_created', 'Contato Criado'),
        ('manual', 'Manual'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='automation_rules',
        verbose_name='Empresa',
    )
    name = models.CharField('Nome', max_length=255)
    trigger = models.CharField('Gatilho', max_length=50, choices=TRIGGER_CHOICES)
    conditions_json = models.JSONField('Condições', default=dict, blank=True)
    actions_json = models.JSONField('Ações', default=dict, blank=True)
    is_active = models.BooleanField('Ativo', default=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Regra de Automação'
        verbose_name_plural = 'Regras de Automação'

    def __str__(self):
        return f'{self.name} - {self.get_trigger_display()}'


class AgentConfig(models.Model):
    company = models.OneToOneField(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='agent_config',
        verbose_name='Empresa',
    )
    agent_name = models.CharField(
        'Nome do agente',
        max_length=100,
        default='Assistente',
    )
    tone_of_voice = models.CharField(
        'Tom de voz',
        max_length=100,
        default='Profissional e cordial',
    )
    prompt_base = models.TextField(
        'Prompt base',
        blank=True,
        default='',
    )
    transfer_to_human_enabled = models.BooleanField(
        'Transferência para humano habilitada',
        default=True,
    )
    handoff_message = models.TextField(
        'Mensagem de transferência',
        blank=True,
        default='Vou encaminhar você para um atendente humano.',
    )
    out_of_hours_message = models.TextField(
        'Mensagem fora do horário',
        blank=True,
        default='No momento estamos fora do horário de atendimento. Retornaremos assim que possível.',
    )
    is_active = models.BooleanField(
        'Agente ativo',
        default=True,
    )
    created_at = models.DateTimeField(
        'Criado em',
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        'Atualizado em',
        auto_now=True,
    )

    class Meta:
        verbose_name = 'Configuração do Agente'
        verbose_name_plural = 'Configurações do Agente'

    def __str__(self):
        return f'{self.company.name} - {self.agent_name}'