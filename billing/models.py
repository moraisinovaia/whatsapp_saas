from django.db import models


class AsaasCustomer(models.Model):
    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='asaas_customers',
        verbose_name='Empresa',
    )
    contact = models.ForeignKey(
        'whatsapp.Contact',
        on_delete=models.CASCADE,
        related_name='asaas_customers',
        verbose_name='Contato',
    )
    asaas_customer_id = models.CharField('ID no Asaas', max_length=255, unique=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Cliente Asaas'
        verbose_name_plural = 'Clientes Asaas'

    def __str__(self):
        return f'{self.contact} - {self.asaas_customer_id}'


class Charge(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pendente'),
        ('received', 'Recebido'),
        ('confirmed', 'Confirmado'),
        ('overdue', 'Vencido'),
        ('refunded', 'Estornado'),
        ('cancelled', 'Cancelado'),
        ('failed', 'Falhou'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='charges',
        verbose_name='Empresa',
    )
    contact = models.ForeignKey(
        'whatsapp.Contact',
        on_delete=models.CASCADE,
        related_name='charges',
        verbose_name='Contato',
    )
    asaas_customer = models.ForeignKey(
        AsaasCustomer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='charges',
        verbose_name='Cliente Asaas',
    )
    external_id = models.CharField('ID Externo (Asaas)', max_length=255, unique=True, null=True, blank=True)
    description = models.CharField('Descrição', max_length=500)
    amount = models.DecimalField('Valor', max_digits=10, decimal_places=2)
    due_date = models.DateField('Vencimento')
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_link = models.URLField('Link de Pagamento', blank=True, null=True)
    invoice_url = models.URLField('URL do Boleto', blank=True, null=True)
    raw_payload_json = models.JSONField('Payload Bruto', default=dict, blank=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'Cobrança'
        verbose_name_plural = 'Cobranças'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.contact} - R${self.amount} ({self.get_status_display()})'