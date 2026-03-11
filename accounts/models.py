from django.conf import settings
from django.db import models


class CompanyUser(models.Model):
    ROLE_CHOICES = [
        ('owner', 'Proprietário'),
        ('admin', 'Administrador'),
        ('member', 'Membro'),
    ]

    company = models.ForeignKey(
        'companies.Company',
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='Empresa',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='company_memberships',
        verbose_name='Usuário',
    )
    role = models.CharField('Papel', max_length=20, choices=ROLE_CHOICES, default='member')
    created_at = models.DateTimeField('Criado em', auto_now_add=True)

    class Meta:
        verbose_name = 'Membro da Empresa'
        verbose_name_plural = 'Membros das Empresas'
        unique_together = ['company', 'user']

    def __str__(self):
        return f'{self.user} - {self.company} ({self.get_role_display()})'