"""
استلام دفعات شام كاش عبر 4reply (Payment methods).
Docs overview: https://developers.4reply.com/docs
API:
  POST /payment-methods/shamcash/receiver
  GET  /payment-methods/shamcash/payments/{transaction_id}
"""
from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

import requests
from django.conf import settings

from .fourreply import FourReplyError, _api_key, _base_url, _headers

logger = logging.getLogger(__name__)

METHOD = 'shamcash'


def _friendly_error(data: Any, fallback: str) -> tuple[str, Optional[str]]:
    if not isinstance(data, dict):
        return fallback, None
    error = data.get('error')
    code = None
    if isinstance(error, dict):
        code = error.get('code') or error.get('upstream_code')
        msg = error.get('message') or error.get('code') or ''
    else:
        msg = str(error or data.get('message') or data.get('detail') or data.get('reply') or '')
    friendly = {
        'INSUFFICIENT_BALANCE': 'رصيد/باقة 4reply غير كافية',
        'PACKAGE_REQUIRED': 'يلزم شراء باقة شام كاش على shamcash.4reply.com',
        'SERVICE_UNAVAILABLE': 'خدمة شام كاش غير متاحة حالياً',
        'NOT_FOUND': 'رقم العملية غير موجود',
        'REQUEST_REJECTED': 'حساب شام كاش غير مربوط على 4reply. اربط الحساب من shamcash.4reply.com',
        'INVALID_INPUT': 'بيانات العملية غير صحيحة',
        'VALIDATION_ERROR': 'بيانات الطلب غير صالحة',
    }
    if code in friendly:
        return friendly[code], code
    if msg and 'لم تربط حساب شام كاش' in str(msg):
        return 'حساب شام كاش غير مربوط على 4reply. اربط الحساب من shamcash.4reply.com', code
    return (str(msg).strip() or fallback)[:225], code


def get_receiver(*, amount: Decimal | str | float, currency: str = 'USD') -> dict:
    """أين يرسل العميل هذا المبلغ عبر شام كاش."""
    if not _api_key():
        raise FourReplyError(
            'مفتاح 4reply غير مضبوط',
            code='MISSING_API_KEY',
        )
    try:
        amount_dec = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FourReplyError('مبلغ غير صالح', code='INVALID_AMOUNT') from exc
    if amount_dec <= 0:
        raise FourReplyError('المبلغ يجب أن يكون أكبر من صفر', code='INVALID_AMOUNT')

    url = f'{_base_url()}/payment-methods/{METHOD}/receiver'
    payload = {
        'amount': str(amount_dec.normalize() if amount_dec == amount_dec.to_integral() else amount_dec),
        'currency': (currency or 'USD').upper(),
    }
    # Prefer plain string without scientific notation
    payload['amount'] = format(amount_dec, 'f').rstrip('0').rstrip('.') if '.' in format(amount_dec, 'f') else format(amount_dec, 'f')

    logger.info('[shamcash] receiver amount=%s currency=%s', payload['amount'], payload['currency'])
    response = requests.post(url, headers=_headers(), json=payload, timeout=45)
    try:
        data = response.json()
    except ValueError:
        data = {'raw': response.text[:500]}

    if response.status_code >= 400:
        msg, code = _friendly_error(data, f'HTTP {response.status_code}')
        raise FourReplyError(msg, code=code, payload=data)
    return data if isinstance(data, dict) else {'data': data}


def check_payment(transaction_id: str) -> dict:
    """التحقق من دفعة عميل برقم عملية شام كاش."""
    tx = (transaction_id or '').strip()
    if not tx:
        raise FourReplyError('رقم العملية مطلوب', code='MISSING_TRANSACTION_ID')
    if not _api_key():
        raise FourReplyError('مفتاح 4reply غير مضبوط', code='MISSING_API_KEY')

    url = f'{_base_url()}/payment-methods/{METHOD}/payments/{tx}'
    logger.info('[shamcash] check payment tx=%s', tx)
    response = requests.get(url, headers=_headers(), timeout=45)
    try:
        data = response.json()
    except ValueError:
        data = {'raw': response.text[:500]}

    if response.status_code >= 400:
        msg, code = _friendly_error(data, f'HTTP {response.status_code}')
        raise FourReplyError(msg, code=code or 'NOT_FOUND', payload=data)
    return data if isinstance(data, dict) else {'data': data}


def extract_receiver_address(receiver_data: dict) -> str:
    if not isinstance(receiver_data, dict):
        return ''
    for key in ('account_address', 'address', 'receiver', 'receiver_address', 'account'):
        val = receiver_data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, dict):
            nested = val.get('account_address') or val.get('address') or val.get('id')
            if nested:
                return str(nested).strip()
    data = receiver_data.get('data')
    if isinstance(data, dict):
        return extract_receiver_address(data)
    return ''


def extract_payment_amount(payment_data: dict) -> Optional[Decimal]:
    if not isinstance(payment_data, dict):
        return None
    candidates = [
        payment_data.get('amount'),
        payment_data.get('quantity'),
        payment_data.get('value'),
    ]
    details = payment_data.get('details')
    if isinstance(details, dict):
        candidates.extend([details.get('amount'), details.get('quantity')])
    data = payment_data.get('data')
    if isinstance(data, dict):
        candidates.extend([data.get('amount'), data.get('quantity')])
        nested = data.get('details')
        if isinstance(nested, dict):
            candidates.extend([nested.get('amount'), nested.get('quantity')])

    for raw in candidates:
        if raw is None or raw == '':
            continue
        try:
            return Decimal(str(raw))
        except (InvalidOperation, TypeError, ValueError):
            continue
    return None


def extract_payment_currency(payment_data: dict) -> str:
    if not isinstance(payment_data, dict):
        return ''
    for key in ('currency',):
        val = payment_data.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip().upper()
    details = payment_data.get('details')
    if isinstance(details, dict) and details.get('currency'):
        return str(details['currency']).strip().upper()
    data = payment_data.get('data')
    if isinstance(data, dict) and data.get('currency'):
        return str(data['currency']).strip().upper()
    return ''


def is_payment_successful(payment_data: dict) -> bool:
    if not isinstance(payment_data, dict):
        return False
    if payment_data.get('error'):
        return False
    status = str(payment_data.get('status') or '').lower()
    try:
        status_code = int(payment_data.get('status_code')) if payment_data.get('status_code') is not None else None
    except (TypeError, ValueError):
        status_code = None
    if status_code == 1 or status in ('completed', 'success', 'paid', 'received', 'ok'):
        return True
    # Some payment-check payloads only return the operation fields
    if extract_payment_amount(payment_data) is not None and not payment_data.get('error'):
        if status in ('', 'completed', 'success', 'paid', 'received') or status_code in (None, 1):
            # Treat as success if amount present and no explicit failure
            if status_code in (0, 2):
                return False
            if status in ('failed', 'rejected', 'error'):
                return False
            return True
    return False
