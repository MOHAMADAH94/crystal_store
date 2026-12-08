"""
عميل 4reply لشحن ببجي (UC) وفري فاير.
Docs: https://developers.4reply.com/docs/uc
      https://developers.4reply.com/docs/freefire
"""
from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from typing import Any, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class FourReplyError(Exception):
    def __init__(self, message: str, code: Optional[str] = None, payload: Any = None):
        super().__init__(message)
        self.code = code
        self.payload = payload


def _api_key() -> str:
    return (getattr(settings, 'FOURREPLY_API_KEY', None) or '').strip()


def _base_url() -> str:
    return (getattr(settings, 'FOURREPLY_API_BASE_URL', None) or 'https://api.4reply.com').rstrip('/')


def _headers() -> dict:
    key = _api_key()
    if not key:
        raise FourReplyError(
            'مفتاح 4reply غير مضبوط. ضع FOURREPLY_API_KEY في الإعدادات أو متغيرات البيئة.',
            code='MISSING_API_KEY',
        )
    return {
        'X-API-Key': key,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }


def is_configured() -> bool:
    return bool(_api_key())


def is_code_stock_product(product_id: str) -> bool:
    """منتجات تُنفَّذ بكود من مخزون 4reply على آيدي اللاعب (UC / Free Fire PIN)."""
    pid = (product_id or '').strip().lower()
    return pid.startswith('uc:') or pid.startswith('freefire:pin-')


def list_products(category: str) -> list:
    """category: uc | freefire | freefire-code"""
    url = f'{_base_url()}/categories/{category}/products'
    response = requests.get(url, headers=_headers(), timeout=30)
    response.raise_for_status()
    data = response.json()
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get('results') or data.get('products') or data.get('data') or []
    return []


def inquire(product_id: str, player_id: str, quantity: int = 1) -> dict:
    """تحقق اختياري ومجاني من معرف اللاعب."""
    url = f'{_base_url()}/inquiries'
    payload = {
        'product_id': product_id,
        'fields': {'player_id': str(player_id)},
        'quantity': quantity,
    }
    response = requests.post(url, headers=_headers(), json=payload, timeout=30)
    try:
        data = response.json()
    except ValueError:
        data = {'raw': response.text}
    if response.status_code >= 400:
        raise FourReplyError(
            _extract_error_message(data) or f'HTTP {response.status_code}',
            code=_extract_error_code(data),
            payload=data,
        )
    return data


def create_order(
    *,
    product_id: str,
    player_id: str,
    quantity: int = 1,
    order_id: Optional[str] = None,
    code: Optional[str] = None,
    webhook_url: Optional[str] = None,
) -> dict:
    """
    إنشاء طلب شحن على 4reply.
    يعيد كائن الطلب كاملاً من الـ API.
    """
    url = f'{_base_url()}/orders'
    order_uuid = order_id or str(uuid.uuid4())
    fields: dict[str, str] = {'player_id': str(player_id)}
    if code:
        fields['code'] = str(code)

    payload: dict[str, Any] = {
        'order_id': order_uuid,
        'product_id': product_id,
        'quantity': int(quantity) if quantity else 1,
        'fields': fields,
    }

    hook = webhook_url or getattr(settings, 'FOURREPLY_WEBHOOK_URL', '') or ''
    if hook:
        payload['webhook_url'] = hook

    logger.info(
        '[4reply] create_order product_id=%s player_id=%s qty=%s order_id=%s',
        product_id,
        player_id,
        quantity,
        order_uuid,
    )

    response = requests.post(url, headers=_headers(), json=payload, timeout=60)
    try:
        data = response.json()
    except ValueError:
        data = {
            'status': 'failed',
            'status_code': 0,
            'reply': response.text[:500],
            'error': {'code': 'INVALID_JSON', 'message': response.text[:500]},
            'order_id': order_uuid,
        }

    if 'order_id' not in data:
        data['order_id'] = order_uuid

    logger.info(
        '[4reply] response status=%s status_code=%s http=%s',
        data.get('status'),
        data.get('status_code'),
        response.status_code,
    )

    # حتى مع HTTP 4xx نعيد الجسم لمعالج الحالة
    if response.status_code >= 500:
        raise FourReplyError(
            _extract_error_message(data) or f'HTTP {response.status_code}',
            code=_extract_error_code(data) or 'SERVICE_UNAVAILABLE',
            payload=data,
        )

    return data


def get_order(order_id: str) -> dict:
    url = f'{_base_url()}/orders/{order_id}'
    response = requests.get(url, headers=_headers(), timeout=30)
    try:
        data = response.json()
    except ValueError:
        data = {'raw': response.text}
    if response.status_code >= 400:
        raise FourReplyError(
            _extract_error_message(data) or f'HTTP {response.status_code}',
            code=_extract_error_code(data),
            payload=data,
        )
    return data


def _extract_error_message(data: Any) -> str:
    if not isinstance(data, dict):
        return str(data) if data else ''
    error = data.get('error')
    if isinstance(error, dict):
        return str(error.get('message') or error.get('code') or '')
    if isinstance(error, str):
        return error
    return str(data.get('reply') or data.get('msg') or data.get('detail') or '')


def _extract_error_code(data: Any) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    error = data.get('error')
    if isinstance(error, dict):
        return error.get('code')
    return None


def map_status_code(status_code: Any, status: Any = None) -> str:
    """
    يحوّل رد 4reply إلى حالات المتجر: done | pending | rejected
    status_code: 1 completed, 2 invalid, 0 failed, 3 waiting code, 4 partial
    """
    try:
        code = int(status_code) if status_code is not None else None
    except (TypeError, ValueError):
        code = None

    status_text = str(status or '').lower()

    if code == 1 or status_text in ('completed', 'done', 'success'):
        return 'done'
    if code == 4 or status_text in ('partially_completed', 'partial'):
        # اعتبر الجزئي مكتملاً مع ملاحظة في الرد
        return 'done'
    # 3 = بانتظار كود جديد (نفس order_id يُعاد مع code أو من المخزون)
    if code == 3 or status_text in ('pending', 'processing', 'waiting', 'waiting_for_code'):
        return 'pending'
    if code in (0, 2) or status_text in ('failed', 'rejected', 'error'):
        return 'rejected'
    if status_text in ('completed',):
        return 'done'
    return 'pending'


def build_response_text(order_data: dict) -> str:
    error = order_data.get('error')
    error_code = ''
    if isinstance(error, dict):
        error_code = str(error.get('upstream_code') or error.get('code') or '')

    # رسائل أوضح للحالات الشائعة بدل النص العام من 4reply
    friendly = {
        'INSUFFICIENT_BALANCE': 'رصيد حساب 4reply غير كافٍ',
        'OUT_OF_STOCK': 'لا يوجد كود من هذه الباقة في مخزون 4reply',
        'PACKAGE_EMPTY': 'باقة العمليات لدى 4reply منتهية',
        'API_PURCHASE_ACCOUNT_REQUIRED': 'حساب Razer المرتبط بـ 4reply بدون رصيد كافٍ',
        'NOT_FOUND': 'معرف المنتج غير موجود في 4reply',
        'INVALID_INPUT': 'معرف اللاعب غير صالح أو المنطقة غير مدعومة',
        'INVALID_CODE': 'الكود غير صالح',
        'CODE_USED': 'الكود مستخدم مسبقاً',
        'CODE_DENOMINATION_MISMATCH': 'الكود في المخزون لفئة جواهر مختلفة',
        'INVALID_CODE_FORMAT': 'صيغة كود فري فاير غير صحيحة',
        'ORDER_FAILED': 'فشل الشحن من المزود',
        'PRICE_CHANGED': 'تغيّر سعر المنتج لدى 4reply',
        'SERVICE_UNAVAILABLE': 'خدمة 4reply غير متاحة حالياً',
        'NO_ACCOUNTS_AVAILABLE': 'لا يوجد حساب مزود جاهز على uc.4reply.com',
        'LOGIN_FAILED': 'فشل تسجيل دخول حساب المزود على 4reply',
    }
    if error_code in friendly:
        return friendly[error_code][:225]

    reply = order_data.get('reply') or order_data.get('msg') or ''
    if reply:
        text = str(reply)
        if error_code and error_code not in text:
            text = f'{text} ({error_code})'
        return text[:225]

    if isinstance(error, dict):
        msg = error.get('message') or error.get('code') or ''
        if msg:
            return str(msg)[:225]

    try:
        sc = int(order_data.get('status_code')) if order_data.get('status_code') is not None else None
    except (TypeError, ValueError):
        sc = None
    if sc == 3:
        return 'بانتظار كود من المخزون لإتمام الشحن على الآيدي'[:225]

    status = order_data.get('status') or ''
    code = order_data.get('status_code')
    return f'الحالة: {status} ({code})'[:225]


def apply_fourreply_result(order_detail, order_data: dict, *, refund_if_rejected: bool = True) -> str:
    """
    يحدّث OrderDetails من رد 4reply، ويعيد الاسترداد عند الرفض إن لزم.
    يعيد الحالة النهائية: done | pending | rejected
    """
    from accounts.models import BalanceLog

    external_id = (
        order_data.get('order_id')
        or order_data.get('orderId')
        or order_data.get('reference')
    )
    if external_id:
        order_detail.external_order_id = str(external_id)[:225]

    new_status = map_status_code(
        order_data.get('status_code', order_data.get('status')),
        order_data.get('status'),
    )
    order_detail.status = new_status
    order_detail.response = build_response_text(order_data)

    if new_status == 'rejected' and refund_if_rejected and not order_detail.has_been_refunded:
        try:
            user_profile = order_detail.order.user.userprofile
            refund_amount = Decimal(str(order_detail.final_price))
            old_bal = user_profile.balance
            user_profile.balance += refund_amount
            user_profile.save(update_fields=['balance'])
            BalanceLog.objects.create(
                user_profile=user_profile,
                old_balance=old_bal,
                new_balance=user_profile.balance,
                description=f'تحديث الرصيد — استرداد طلب #{order_detail.order_id}',
            )
            order_detail.has_been_refunded = True
        except Exception as exc:
            logger.exception('[4reply] refund failed for order_detail=%s: %s', order_detail.id, exc)

    order_detail.save()
    return new_status


def fulfill_package_order(order_detail, *, code: Optional[str] = None) -> dict:
    """
    يرسل باقة الطلب إلى 4reply ويحدّث الحالة.

    لـ UC و Free Fire PIN: إذا لم يُمرَّر code، 4reply يسحب كوداً من مخزونك
    وينفّذه على player_id تلقائياً.
    """
    package = order_detail.Package
    product_id = (package.provider_product_id or '').strip()
    if not product_id:
        raise FourReplyError('الباقة بدون provider_product_id لـ 4reply', code='MISSING_PRODUCT_ID')

    # شحن بالكود: الكمية دائماً 1 — تنفيذ كود واحد على الآيدي
    if is_code_stock_product(product_id):
        qty_int = 1
    else:
        qty = order_detail.quantity
        try:
            qty_int = int(qty) if Decimal(str(qty)) % 1 == 0 else 1
        except Exception:
            qty_int = 1
        if qty_int < 1:
            qty_int = 1

    # إعادة استخدام نفس order_id إن وُجد لتجنب التكرار (مهم عند pending)
    existing_id = order_detail.external_order_id or None
    order_data = create_order(
        product_id=product_id,
        player_id=order_detail.gamer_id,
        quantity=qty_int,
        order_id=existing_id,
        code=code,
    )
    apply_fourreply_result(order_detail, order_data)

    # طلب بالكود بقي معلّقاً: أعد قراءة الحالة مرة (نفس order_id)
    if (
        is_code_stock_product(product_id)
        and order_detail.status == 'pending'
        and order_detail.external_order_id
    ):
        try:
            refreshed = get_order(order_detail.external_order_id)
            apply_fourreply_result(order_detail, refreshed)
            order_data = refreshed
        except FourReplyError as exc:
            logger.warning('[4reply] code-stock refresh after create failed: %s', exc)

    return order_data
