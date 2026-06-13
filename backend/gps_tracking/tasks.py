from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from allocations.models import AllocationOrder, AllocationStatus
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def check_gps_stale_orders(self):
    threshold = timezone.now() - timedelta(hours=24)
    stale_orders = AllocationOrder.objects.filter(
        status=AllocationStatus.IN_TRANSIT,
        last_gps_update__lt=threshold,
    ).select_related(
        'created_by', 'from_warehouse', 'to_warehouse', 'brand'
    )

    checked_count = 0
    alerted_count = 0

    for order in stale_orders:
        checked_count += 1
        hours_stale = (timezone.now() - order.last_gps_update).total_seconds() / 3600 if order.last_gps_update else 999

        subject = f'【GPS告警】调拨单 {order.order_no} 在途超过24小时无更新'
        message = f'''调拨单详情:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
调拨单号: {order.order_no}
标题: {order.title}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
状态: 在途（IN_TRANSIT）
最后GPS更新: {order.last_gps_update}
超时时长: 约 {hours_stale:.1f} 小时
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
调出仓库: {order.from_warehouse.name}
调入仓库: {order.to_warehouse.name}
目标品牌: {order.brand.name}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
创建人: {order.created_by.username}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️ 请冷链物流人员及时更新GPS轨迹，确保食品安全追踪。

此邮件由系统自动发送，请勿回复。
'''
        recipients = []
        if order.created_by and order.created_by.email:
            recipients.append(order.created_by.email)
        if order.created_by and order.created_by.username:
            from accounts.models import User
            logistics_users = User.objects.filter(role='logistics', is_active=True)
            for lu in logistics_users:
                if lu.email:
                    recipients.append(lu.email)

        recipients = list(set(recipients))

        if recipients:
            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'coldchain@coldchain.local',
                    recipient_list=recipients,
                    fail_silently=False,
                )
                alerted_count += 1
                logger.info(f'Alerted for stale order {order.order_no}: {recipients}')
            except Exception as e:
                logger.error(f'Failed to send alert for order {order.order_no}: {e}')
                raise self.retry(exc=e, countdown=60)

    return f'Checked {checked_count} stale in-transit orders, alerted {alerted_count}.'


@shared_task
def send_delivery_reminder(order_id):
    try:
        order = AllocationOrder.objects.select_related(
            'created_by', 'brand', 'from_warehouse', 'to_warehouse'
        ).get(id=order_id)
    except AllocationOrder.DoesNotExist:
        return f'Order {order_id} not found'

    subject = f'【提醒】调拨单 {order.order_no} 已到达待签收状态'
    message = f'''调拨单 {order.order_no} 已完成出库，正在运输途中。

请相关人员做好签收准备。

如有任何问题，请联系系统管理员。
'''
    recipients = []
    if order.brand and order.brand.email:
        recipients.append(order.brand.email)

    if recipients:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'coldchain@coldchain.local',
            recipient_list=recipients,
            fail_silently=True,
        )

    return f'Sent delivery reminder for order {order.order_no}'
