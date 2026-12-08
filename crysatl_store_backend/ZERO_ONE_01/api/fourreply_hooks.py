"""
Webhook وتحقق اللاعب لـ 4reply.
Endpoint المتوقع: POST /api/hook/order/
"""
from __future__ import annotations

import hmac
import logging

from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from rest_framework import permissions, status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from orders.models import OrderDetails
from orders.fourreply import (
    FourReplyError,
    apply_fourreply_result,
    inquire,
    is_configured,
)

logger = logging.getLogger(__name__)


def _keys_match(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    try:
        return hmac.compare_digest(provided, expected)
    except Exception:
        return provided == expected


@csrf_exempt
@api_view(['POST'])
@authentication_classes([])
@permission_classes([permissions.AllowAny])
def fourreply_order_webhook(request):
    """
    يستقبل تحديثات حالة الطلب من 4reply.
    يجب ضبط عنوان الـ webhook على:
      https://YOUR_DOMAIN/api/hook/order/
    """
    expected = (getattr(settings, 'FOURREPLY_API_KEY', None) or '').strip()
    provided = (
        request.headers.get('api-token')
        or request.headers.get('Api-Token')
        or request.headers.get('X-API-Key')
        or ''
    ).strip()

    if not expected or not _keys_match(provided, expected):
        return Response({'error': 'unauthorized'}, status=status.HTTP_401_UNAUTHORIZED)

    event = request.headers.get('X-4reply-Event') or request.data.get('event') or ''
    if event == 'webhook.test':
        return Response({'ok': True, 'event': event})

    payload = request.data if isinstance(request.data, dict) else {}
    order_obj = payload.get('order') if isinstance(payload.get('order'), dict) else payload
    order_id = (
        payload.get('order_id')
        or payload.get('orderId')
        or (order_obj.get('order_id') if isinstance(order_obj, dict) else None)
    )

    if not order_id:
        return Response({'error': 'missing order_id'}, status=status.HTTP_400_BAD_REQUEST)

    detail = (
        OrderDetails.objects.select_related('order', 'order__user', 'Package')
        .filter(external_order_id=str(order_id))
        .first()
    )
    if not detail:
        logger.warning('[4reply webhook] unknown order_id=%s event=%s', order_id, event)
        # نجاوب 200 حتى لا يعيد الإرسال بلا فائدة بعد إنشاء الطلب محلياً لاحقاً
        return Response({'ok': True, 'matched': False})

    apply_fourreply_result(detail, order_obj if isinstance(order_obj, dict) else payload)
    logger.info(
        '[4reply webhook] updated detail=%s status=%s event=%s',
        detail.id,
        detail.status,
        event,
    )
    return Response({'ok': True, 'matched': True, 'status': detail.status})


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def fourreply_player_check(request):
    """
    تحقق من معرف اللاعب قبل الشراء.
    body: { "package_id": 1 } أو { "product_id": "freefire:28", "player_id": "..." }
    """
    if not is_configured():
        return Response(
            {'error': 'مفتاح 4reply غير مضبوط على السيرفر'},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    package_id = request.data.get('package_id')
    product_id = request.data.get('product_id')
    player_id = request.data.get('player_id') or request.data.get('gamer_id')

    if package_id:
        from products.models import Package

        try:
            package = Package.objects.select_related('product').get(id=package_id)
        except Package.DoesNotExist:
            return Response({'error': 'الباقة غير موجودة'}, status=status.HTTP_404_NOT_FOUND)
        if not package.uses_fourreply():
            return Response(
                {'error': 'هذه الباقة غير مربوطة بـ 4reply'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        product_id = package.provider_product_id
        if not player_id:
            return Response({'error': 'player_id مطلوب'}, status=status.HTTP_400_BAD_REQUEST)

    if not product_id or not player_id:
        return Response(
            {'error': 'product_id و player_id مطلوبان'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        inquiry = inquire(str(product_id), str(player_id))
    except FourReplyError as exc:
        return Response(
            {'error': str(exc), 'code': exc.code, 'details': exc.payload},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as exc:
        logger.exception('[4reply] player check failed')
        return Response({'error': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

    details = inquiry.get('details') if isinstance(inquiry, dict) else {}
    return Response(
        {
            'ok': True,
            'product_id': product_id,
            'player_id': player_id,
            'player_name': (details or {}).get('player_name'),
            'region': (details or {}).get('region'),
            'amount_due': inquiry.get('amount_due') if isinstance(inquiry, dict) else None,
            'inquiry': inquiry,
        }
    )
