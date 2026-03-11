from django.db import models


class WhatsAppAccount(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='whatsapp_accounts',
        verbose_name='Empresa',
    )
    phone_number_id = models.CharField('Phone Number ID', max_length=100, unique=True)
    business_account_id = models.CharField('Business Account ID', max_length=100)
    display_phone = models.CharField('Número Exibido', max_length=20, blank=True)
    access_token_ref = models.CharField('Referência do Token', max_length=255)
    verify_token_ref = models.CharField('Token de Verificação', max_length=255)
    is_active = models.BooleanField('Ativo', default=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Conta WhatsApp'
        verbose_name_plural = 'Contas WhatsApp'

    def __str__(self):
        return f'{self.company} - {self.display_phone or self.phone_number_id}'


class Contact(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='contacts',
        verbose_name='Empresa',
    )
    name = models.CharField('Nome', max_length=255, blank=True)
    phone = models.CharField('Telefone', max_length=20)
    whatsapp_id = models.CharField('WhatsApp ID', max_length=100)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Contato'
        verbose_name_plural = 'Contatos'
        unique_together = ['company', 'whatsapp_id']

    def __str__(self):
        return self.name or self.phone


class Conversation(models.Model):
    STATUS_CHOICES = [
        ('open', 'Aberta'),
        ('closed', 'Fechada'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Empresa',
    )
    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Contato',
    )
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='open')
    last_message_at = models.DateTimeField('Última Mensagem', null=True, blank=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Conversa'
        verbose_name_plural = 'Conversas'
        ordering = ['-last_message_at']

    def __str__(self):
        return f'{self.contact} - {self.status}'


class Message(models.Model):
    DIRECTION_CHOICES = [
        ('inbound', 'Recebida'),
        ('outbound', 'Enviada'),
    ]
    STATUS_CHOICES = [
        ('received', 'Recebida'),
        ('sent', 'Enviada'),
        ('delivered', 'Entregue'),
        ('read', 'Lida'),
        ('failed', 'Falhou'),
    ]
    TYPE_CHOICES = [
        ('text', 'Texto'),
        ('image', 'Imagem'),
        ('document', 'Documento'),
        ('audio', 'Áudio'),
        ('video', 'Vídeo'),
        ('template', 'Template'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Empresa',
    )
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Conversa',
    )
    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Contato',
    )
    direction = models.CharField('Direção', max_length=10, choices=DIRECTION_CHOICES)
    message_type = models.CharField('Tipo', max_length=20, choices=TYPE_CHOICES, default='text')
    provider_message_id = models.CharField('ID do Provedor', max_length=255, blank=True, null=True)
    content = models.TextField('Conteúdo', blank=True)
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='received')
    raw_payload_json = models.JSONField('Payload Bruto', default=dict, blank=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Mensagem'
        verbose_name_plural = 'Mensagens'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_direction_display()} - {self.contact} ({self.created_at})'