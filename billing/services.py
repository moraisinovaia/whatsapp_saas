import logging

import requests

from django.conf import settings

from whatsapp.models import Contact
from .models import AsaasCustomer, Charge

logger = logging.getLogger(__name__)

ASAAS_API_URL = getattr(settings, 'ASAAS_API_URL', 'https://sandbox.asaas.com/api/v3')
ASAAS_API_KEY = getattr(settings, 'ASAAS_API_KEY', '')


def _get_headers():
    return {
        'Content-Type': 'application/json',
        'access_token': ASAAS_API_KEY,
    }


def get_or_create_asaas_customer(contact):
    """
    Busca ou cria um cliente no Asaas vinculado ao contato.
    """
    existing = AsaasCustomer.objects.filter(contact=contact).first()
    if existing:
        return existing

    payload = {
        'name': contact.name or f'Contato {contact.phone}',
        'phone': contact.phone,
        'externalReference': str(contact.id),
    }

    try:
        response = requests.post(
            f'{ASAAS_API_URL}/customers',
            json=payload,
            headers=_get_headers(),
        )
        response.raise_for_status()
        data = response.json()

        asaas_customer = AsaasCustomer.objects.create(
            company=contact.company,
            contact=contact,
            asaas_customer_id=data['id'],
        )
        logger.info(f'Cliente Asaas criado: {data["id"]} para {contact}')
        return asaas_customer

    except Exception as e:
        logger.error(f'Erro ao criar cliente no Asaas: {e}')
        raise


def create_charge(contact, description, amount, due_date, billing_type='PIX'):
    """
    Cria uma cobrança no Asaas para o contato.
    billing_type pode ser: BOLETO, PIX, CREDIT_CARD
    """
    asaas_customer = get_or_create_asaas_customer(contact)

    payload = {
        'customer': asaas_customer.asaas_customer_id,
        'billingType': billing_type,
        'value': float(amount),
        'dueDate': due_date.strftime('%Y-%m-%d'),
        'description': description,
        'externalReference': str(contact.id),
    }

    try:
        response = requests.post(
            f'{ASAAS_API_URL}/payments',
            json=payload,
            headers=_get_headers(),
        )
        response.raise_for_status()
        data = response.json()

        charge = Charge.objects.create(
            company=contact.company,
            contact=contact,
            asaas_customer=asaas_customer,
            external_id=data.get('id'),
            description=description,
            amount=amount,
            due_date=due_date,
            status='pending',
            payment_link=data.get('invoiceUrl', ''),
            invoice_url=data.get('bankSlipUrl', ''),
            raw_payload_json=data,
        )
        logger.info(f'Cobrança criada: {charge.external_id} - R${amount}')
        return charge

    except Exception as e:
        logger.error(f'Erro ao criar cobrança no Asaas: {e}')
        raise