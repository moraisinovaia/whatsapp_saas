import logging
from decimal import Decimal

import requests
from django.conf import settings

from .models import AsaasCustomer, Charge

logger = logging.getLogger(__name__)

ASAAS_API_URL = getattr(settings, 'ASAAS_API_URL', 'https://sandbox.asaas.com/api/v3')
ASAAS_API_KEY = getattr(settings, 'ASAAS_API_KEY', '')

DEFAULT_TIMEOUT = 15


class AsaasServiceError(Exception):
    pass


class AsaasValidationError(AsaasServiceError):
    pass


def _get_headers():
    return {
        'Content-Type': 'application/json',
        'access_token': ASAAS_API_KEY,
    }


def _clean_document(value: str | None) -> str:
    if not value:
        return ''
    return ''.join(ch for ch in str(value) if ch.isdigit())


def _raise_asaas_error(response: requests.Response):
    try:
        data = response.json()
    except Exception:
        data = {}

    errors = data.get('errors') or []
    if errors:
        message = '; '.join(
            f"{err.get('code', 'error')}: {err.get('description', 'Erro desconhecido')}"
            for err in errors
        )
    else:
        message = f'Erro Asaas HTTP {response.status_code}'

    if response.status_code < 500:
        raise AsaasValidationError(message)

    raise AsaasServiceError(message)


def _request(method: str, path: str, *, json=None):
    url = f'{ASAAS_API_URL}{path}'
    response = requests.request(
        method=method,
        url=url,
        json=json,
        headers=_get_headers(),
        timeout=DEFAULT_TIMEOUT,
    )

    if response.status_code >= 400:
        _raise_asaas_error(response)

    return response.json()


def _normalize_charge_status(asaas_status: str | None) -> str:
    mapping = {
        'PENDING': 'pending',
        'RECEIVED': 'received',
        'CONFIRMED': 'confirmed',
        'OVERDUE': 'overdue',
        'REFUNDED': 'refunded',
        'RECEIVED_IN_CASH': 'received',
        'REFUND_REQUESTED': 'refunded',
        'CHARGEBACK_REQUESTED': 'failed',
        'CHARGEBACK_DISPUTE': 'failed',
        'AWAITING_CHARGEBACK_REVERSAL': 'failed',
        'DUNNING_REQUESTED': 'pending',
        'DUNNING_RECEIVED': 'received',
        'AWAITING_RISK_ANALYSIS': 'pending',
    }
    return mapping.get((asaas_status or '').upper(), 'pending')


def _build_customer_payload(contact):
    cpf_cnpj = _clean_document(getattr(contact, 'cpf_cnpj', ''))
    if not cpf_cnpj:
        raise AsaasValidationError('Contato sem CPF/CNPJ. Preencha o campo cpf_cnpj antes de criar cobrança.')

    return {
        'name': contact.name or f'Contato {contact.phone}',
        'phone': contact.phone,
        'cpfCnpj': cpf_cnpj,
        'externalReference': str(contact.id),
    }


def create_asaas_customer(contact):
    payload = _build_customer_payload(contact)
    data = _request('POST', '/customers', json=payload)

    asaas_customer = AsaasCustomer.objects.create(
        company=contact.company,
        contact=contact,
        asaas_customer_id=data['id'],
    )
    logger.info('Cliente Asaas criado | contact_id=%s asaas_customer_id=%s', contact.id, data['id'])
    return asaas_customer


def update_asaas_customer_document(asaas_customer: AsaasCustomer, contact):
    payload = {
        'cpfCnpj': _clean_document(getattr(contact, 'cpf_cnpj', '')),
    }
    if not payload['cpfCnpj']:
        raise AsaasValidationError('Contato sem CPF/CNPJ. Não foi possível atualizar cliente no Asaas.')

    data = _request('PUT', f'/customers/{asaas_customer.asaas_customer_id}', json=payload)
    logger.info(
        'Cliente Asaas atualizado | contact_id=%s asaas_customer_id=%s',
        contact.id,
        asaas_customer.asaas_customer_id,
    )
    return data


def get_or_create_asaas_customer(contact):
    existing = AsaasCustomer.objects.filter(contact=contact).first()
    if existing:
        # Garante que o documento exista também no Asaas
        update_asaas_customer_document(existing, contact)
        return existing

    return create_asaas_customer(contact)


def create_charge(contact, description, amount, due_date, billing_type='PIX'):
    asaas_customer = get_or_create_asaas_customer(contact)

    payload = {
        'customer': asaas_customer.asaas_customer_id,
        'billingType': billing_type,
        'value': float(amount),
        'dueDate': due_date.strftime('%Y-%m-%d'),
        'description': description,
        'externalReference': str(contact.id),
    }

    data = _request('POST', '/payments', json=payload)

    charge = Charge.objects.create(
        company=contact.company,
        contact=contact,
        asaas_customer=asaas_customer,
        external_id=data.get('id'),
        description=description,
        amount=Decimal(str(amount)),
        due_date=due_date,
        status=_normalize_charge_status(data.get('status')),
        payment_link=data.get('invoiceUrl') or '',
        invoice_url=data.get('bankSlipUrl') or '',
        raw_payload_json=data,
    )

    logger.info(
        'Cobrança criada | charge_id=%s external_id=%s contact_id=%s amount=%s',
        charge.id,
        charge.external_id,
        contact.id,
        amount,
    )
    return charge