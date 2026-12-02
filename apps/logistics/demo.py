"""Yig'ish navbati uchun demo buyurtmalar (muddatsiz — deadline=None).

Buyurtmalar haqiqiy jarayon orqali yaratiladi: zaxira FEFO bo'yicha ajratiladi
(allocate_stock), bir qismiga yig'uvchi tayinlanadi. Hech narsa oldindan yig'ilmaydi —
yig'ishni "Yig'ish" sahifasida o'zingiz sinab ko'rasiz.

Qayta ishga tushirilganda eski DEMO-PICK-* buyurtmalarning band zaxirasi bo'shatiladi
(cancel_order) va ular o'chirilib, qaytadan yaratiladi.
"""
from django.db import transaction
from django.db.models import F, Sum

from apps.accounts.models import User
from apps.warehouse.models import InventoryBatch
from apps.warehouse.services import allocate_stock, cancel_order

from .models import OrderItem, OutboundOrder

PREFIX = 'DEMO-PICK-'

# (ustuvorlik, yig'uvchi tayinlansinmi, mahsulotlar soni, manzil)
PLAN = [
    ('urgent', True, 2, "Toshkent sh., Chilonzor tumani, Bunyodkor ko'chasi, 12"),
    ('high', True, 3, "Samarqand sh., Registon ko'chasi, 5"),
    ('high', False, 1, "Farg'ona sh., Mustaqillik ko'chasi, 21"),
    ('normal', True, 2, "Buxoro sh., Navoiy ko'chasi, 3"),
    ('low', False, 2, "Andijon sh., Bobur shoh ko'chasi, 40"),
]


def _available_products():
    """Erkin zaxirasi bor (ombor, mahsulot) juftlari, eng ko'p qoldiqlilari birinchi."""
    rows = (
        InventoryBatch.objects.filter(condition='available', quantity_on_hand__gt=F('quantity_reserved'))
        .values('product_id', 'product__seller_id', 'location__warehouse_id')
        .annotate(free=Sum(F('quantity_on_hand') - F('quantity_reserved')))
        .order_by('-free')
    )
    return [r for r in rows if r['free'] >= 3]


def reset_picking_demo(user=None):
    old = OutboundOrder.objects.filter(order_number__startswith=PREFIX)
    for order in old:
        cancel_order(order, performed_by=user)  # band zaxirani bo'shatadi
    old.delete()

    stock = _available_products()
    if not stock:
        return {'orders': 0, 'reason': "Erkin zaxira yo'q"}
    picker = User.objects.filter(role='picker', is_active=True).order_by('id').first()

    created = 0
    for n, (priority, assign, item_count, destination) in enumerate(PLAN, start=1):
        # Bitta buyurtma — bitta sotuvchi va bitta ombor
        head = stock[(n - 1) % len(stock)]
        same = [r for r in stock
                if r['product__seller_id'] == head['product__seller_id']
                and r['location__warehouse_id'] == head['location__warehouse_id']]
        lines = same[:item_count]
        with transaction.atomic():
            order = OutboundOrder.objects.create(
                order_number=f'{PREFIX}{n:03d}',
                seller_id=head['product__seller_id'],
                warehouse_id=head['location__warehouse_id'],
                priority=priority,
                destination=destination,
                created_by=user,
                deadline=None,
            )
            ok = True
            for i, row in enumerate(lines):
                item = OrderItem.objects.create(
                    order=order, product_id=row['product_id'], requested_quantity=1 + (n + i) % 3,
                )
                success, _msg = allocate_stock(item, performed_by=user)
                ok = ok and success
            order.status = 'allocated' if ok else 'needs_stock'
            if ok and assign and picker:
                order.assigned_picker = picker
                order.status = 'picking'
            order.save(update_fields=['status', 'assigned_picker'])
        created += 1
    return {'orders': created, 'picker': picker.username if picker else None}
