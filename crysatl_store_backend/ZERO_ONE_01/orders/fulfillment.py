"""
توجيه تنفيذ الطلب للمزود المناسب (4reply أو SW-Games).
"""
from __future__ import annotations

import logging
import uuid
from decimal import Decimal

from accounts.models import BalanceLog

logger = logging.getLogger(__name__)


def fulfill_order_detail(order_detail, *, code=None) -> dict:
    """
    يرسل الطلب للمزود المحدّد على الباقة ويحدّث OrderDetails.
    يعيد dict فيه: provider, status, raw
    """
    package = order_detail.Package

    if package.uses_fourreply():
        from .fourreply import FourReplyError, fulfill_package_order

        try:
            raw = fulfill_package_order(order_detail, code=code)
            return {
                'provider': 'fourreply',
                'status': order_detail.status,
                'raw': raw,
            }
        except FourReplyError as exc:
            logger.warning('[fulfill] 4reply error: %s', exc)
            order_detail.status = 'pending'
            order_detail.response = str(exc)[:225]
            order_detail.save(update_fields=['status', 'response'])
            return {
                'provider': 'fourreply',
                'status': 'pending',
                'raw': {'error': {'code': exc.code, 'message': str(exc)}, 'payload': exc.payload},
            }

    if package.uses_sw_games() or (not package.provider and package.denomination_id):
        return _fulfill_sw_games(order_detail)

    order_detail.status = 'pending'
    order_detail.response = 'الباقة غير مربوطة بمزود شحن (provider_product_id)'[:225]
    order_detail.save(update_fields=['status', 'response'])
    return {
        'provider': None,
        'status': 'pending',
        'raw': {'error': 'NO_PROVIDER'},
    }


def _fulfill_sw_games(order_detail) -> dict:
    from .views import SW_GAMES_api, check_order_status

    package = order_detail.Package
    quantity = order_detail.quantity
    gamer_id = order_detail.gamer_id

    response = SW_GAMES_api(
        product_id=package.denomination_id,
        qty=quantity,
        player_id=gamer_id,
        order_uuid=str(uuid.uuid4()),
    )

    if not response:
        order_detail.status = 'pending'
        order_detail.response = 'فشل إرسال الطلب — SW-Games غير متوفرة'[:225]
        order_detail.save(update_fields=['status', 'response'])
        return {'provider': 'sw_games', 'status': 'pending', 'raw': None}

    error_value = response.get('error')
    response_message = response.get('message', '')
    success = (
        error_value is False
        or error_value == False
        or (isinstance(error_value, str) and error_value.lower() == 'false')
    )

    if success:
        data = response.get('data', {})
        if isinstance(data, dict) and data.get('order_number'):
            order_detail.external_order_id = data.get('order_number')

        if order_detail.external_order_id:
            order_status_data = check_order_status(order_detail.external_order_id)
            if order_status_data:
                api_status = (order_status_data.get('status') or '').lower()
                if api_status in ['done', 'completed', 'success', 'accepted', 'finished']:
                    order_detail.status = 'done'
                elif api_status in ['rejected', 'reject', 'failed', 'fail', 'error']:
                    order_detail.status = 'rejected'
                else:
                    order_detail.status = 'pending'
                notes = order_status_data.get('notes', '')
                order_detail.response = (
                    str(notes) if notes else f'الحالة: {api_status}'
                )[:225]
            else:
                order_detail.status = 'pending'
                order_detail.response = (response_message or 'تم إرسال الطلب')[:225]
        else:
            order_detail.status = 'pending'
            order_detail.response = (response_message or 'تم إرسال الطلب')[:225]
    else:
        order_detail.status = 'pending'
        order_detail.response = (response_message or 'فشل إرسال الطلب')[:225]

    if order_detail.status == 'rejected' and not order_detail.has_been_refunded:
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
            logger.exception('[fulfill] SW-Games refund failed: %s', exc)

    order_detail.save()
    return {
        'provider': 'sw_games',
        'status': order_detail.status,
        'raw': response,
    }
