"""Demo ma'lumotlar: katalog, omborlar, zaxira, harakatlar, kirimlar, buyurtmalar, qaytarishlar,
shuningdek yuklar/haydovchilar/transport va yig'ish navbati demo'lari.

    python manage.py seed_data            # mavjud ma'lumot ustiga (idempotent: get_or_create)
    python manage.py seed_data --if-empty # faqat baza bo'sh bo'lsa (deploy'da ensure_admin chaqiradi)

Xavfsizlik: demo foydalanuvchilarga faqat DEBUG=True da 'Demo1234!' paroli beriladi.
Production'da ular kirish imkoniyatisiz (unusable password) yaratiladi — kerak bo'lsa admin
"Foydalanuvchilar" bo'limida parol o'rnatadi. Admin'ni production'da ensure_admin yaratadi.
"""
import decimal
import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import SellerProfile
from apps.catalog.models import Category, Product
from apps.logistics.models import (
    InboundItem, InboundShipment, OrderItem, OutboundOrder, Package, ReturnRecord, Supplier,
)
from apps.warehouse.models import InventoryBatch, StockMovement, StorageLocation, Warehouse

User = get_user_model()
DEMO_REF = 'DEMO-SEED'

DEMO_USERS = [
    ('manager1', 'warehouse_manager', 'Alibek', 'Toshmatov'),
    ('receiver1', 'receiver', 'Bobur', 'Rahimov'),
    ('picker1', 'picker', 'Jasur', 'Karimov'),
    ('picker2', 'picker', 'Otabek', 'Saidov'),
    ('dispatcher1', 'dispatcher', 'Dilnoza', 'Yusupova'),
    ('returns1', 'returns_operator', 'Nodira', 'Hamidova'),
    ('seller1', 'seller', 'Sardor', 'Ergashev'),
    ('seller2', 'seller', 'Malika', 'Nazarova'),
    ('seller3', 'seller', 'Aziza', 'Qodirova'),
]
SELLERS = [('seller1', 'TechMart Store', 'TMS001'), ('seller2', 'Fashion Hub', 'FHS002'),
           ('seller3', 'Uy-Ro\'zg\'or Market', 'URM003')]
CATEGORIES = [
    ('Elektronika', 'ELEC'), ('Kiyim', 'CLOTH'), ('Oziq-ovqat', 'FOOD'), ('Maishiy texnika', 'HOME'),
    ("O'yinchoqlar", 'TOYS'), ('Kitoblar', 'BOOKS'), ("Go'zallik", 'BEAUTY'), ('Sport', 'SPORT'),
]
# (sotuvchi indeksi, kategoriya, nomi, sku, barcode, tez buziladimi)
PRODUCTS = [
    (0, 'ELEC', 'Samsung Galaxy A55', 'SKU-SA55-001', '8801643845729', False),
    (0, 'ELEC', 'Apple AirPods Pro', 'SKU-APP-002', '194253376057', False),
    (0, 'ELEC', 'Xiaomi Redmi Note 13', 'SKU-XRN13-003', '6941812701232', False),
    (0, 'ELEC', 'JBL Flip 6 kolonka', 'SKU-JBL-009', '6925281995613', False),
    (0, 'ELEC', 'Anker PowerBank 20000', 'SKU-ANK-010', '0194644098728', False),
    (1, 'CLOTH', "Erkaklar ko'ylagi L", 'SKU-EKL-004', '4901780198405', False),
    (1, 'CLOTH', "Ayollar ko'ylagi M", 'SKU-AKM-005', '4901780198412', False),
    (1, 'CLOTH', 'Jinsi shim 32', 'SKU-JNS-011', '4901780198436', False),
    (1, 'CLOTH', 'Qishki kurtka XL', 'SKU-KRT-012', '4901780198443', False),
    (0, 'FOOD', 'Albatta Shokolad 100g', 'SKU-CHOC-006', '4607087101048', True),
    (2, 'FOOD', 'Yashil choy 100 paket', 'SKU-TEA-013', '4780001234567', True),
    (2, 'FOOD', 'Asal 500g', 'SKU-HNY-014', '4780001234574', True),
    (2, 'HOME', "Tovoq to'plami", 'SKU-TP-007', '4901780198429', False),
    (2, 'HOME', 'Elektr choynak 1.7L', 'SKU-KTL-015', '4780001234581', False),
    (2, 'HOME', 'Blender 600W', 'SKU-BLN-016', '4780001234598', False),
    (1, 'TOYS', 'Lego Creator 500 detal', 'SKU-LEG-008', '5702017424279', False),
    (1, 'TOYS', "Yumshoq ayiq o'yinchoq", 'SKU-BER-017', '4780001234604', False),
    (2, 'BOOKS', "O'tkan kunlar (Abdulla Qodiriy)", 'SKU-BK-018', '9789943000018', False),
    (1, 'BEAUTY', 'Yuz kremi 50ml', 'SKU-CRM-019', '4780001234611', True),
    (0, 'SPORT', 'Yoga gilamchasi', 'SKU-YOG-020', '4780001234628', False),
]
DESTINATIONS = [
    "Samarqand, Registon ko'chasi 5", "Buxoro, Navoiy ko'chasi 3", "Andijon, Bobur shoh ko'chasi 40",
    "Namangan, Uychi ko'chasi 12", "Toshkent, Chilonzor 9-kvartal", "Qarshi, Mustaqillik ko'chasi 8",
]


class Command(BaseCommand):
    help = "Demo ma'lumotlarni yuklaydi (--if-empty: faqat baza bo'sh bo'lsa)"

    def add_arguments(self, parser):
        parser.add_argument('--if-empty', action='store_true', help="Mahsulotlar bo'lsa hech narsa qilmaydi")

    def handle(self, *args, **options):
        if options['if_empty'] and Product.objects.exists():
            self.stdout.write("Baza bo'sh emas — demo ma'lumot yuklanmadi")
            return
        rnd = random.Random(2026)
        with transaction.atomic():
            admin = self._users()
            products, wh1, wh2, locations = self._catalog_and_stock(rnd)
            self._movements(rnd, products, admin)
            self._inbound(rnd, products, wh1, admin)
            self._orders(rnd, products, wh1, admin)
            self._returns(rnd, products, admin)

        # Alohida demo'lar (o'z tranzaksiyalari bilan)
        from apps.delivery.demo import reset_demo_data
        from apps.logistics.demo import reset_picking_demo
        reset_demo_data(user=admin)
        reset_picking_demo(user=admin)
        self.stdout.write(self.style.SUCCESS("Demo ma'lumotlar yuklandi"))

    # ── Foydalanuvchilar ─────────────────────────────────────────────────────
    def _users(self):
        if settings.DEBUG and not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(username='admin', email='admin@wms.uz', password='Admin1234!',
                                          first_name='Admin', last_name='User', role='admin')
        for username, role, first, last in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults=dict(role=role, first_name=first, last_name=last, email=f'{username}@wms.uz'),
            )
            if created:
                if settings.DEBUG:
                    user.set_password('Demo1234!')
                else:
                    user.set_unusable_password()
                user.save()
        return User.objects.filter(role='admin').order_by('id').first()

    # ── Katalog, omborlar, partiyalar ────────────────────────────────────────
    def _catalog_and_stock(self, rnd):
        sellers = []
        for username, name, code in SELLERS:
            sp, _ = SellerProfile.objects.get_or_create(
                user=User.objects.get(username=username), defaults={'seller_name': name, 'seller_code': code},
            )
            sellers.append(sp)
        cats = {}
        for name, code in CATEGORIES:
            cats[code], _ = Category.objects.get_or_create(code=code, defaults={'name': name})

        products = []
        for s_idx, cat, name, sku, barcode, perishable in PRODUCTS:
            p, _ = Product.objects.get_or_create(
                seller=sellers[s_idx], sku=sku,
                defaults={
                    'category': cats[cat], 'name': name, 'barcode': barcode, 'is_perishable': perishable,
                    'min_stock_limit': rnd.randint(5, 20),
                    'weight': decimal.Decimal(str(round(rnd.uniform(0.1, 3.0), 2))),
                },
            )
            products.append(p)

        wh1, _ = Warehouse.objects.get_or_create(
            code='WH-TAS-001',
            defaults={'name': 'Toshkent Asosiy Ombori', 'warehouse_type': 'FBW', 'address': 'Toshkent, Yunusobod tumani'},
        )
        wh2, _ = Warehouse.objects.get_or_create(
            code='WH-TAS-002',
            defaults={'name': 'Toshkent FBS Ombori', 'warehouse_type': 'FBS', 'address': "Toshkent, Mirzo Ulug'bek tumani"},
        )
        locations = []
        for wh, zones in ((wh1, 'ABC'), (wh2, 'AB')):
            for zone in zones:
                for rack in range(1, 4):
                    for shelf in range(1, 4):
                        loc, _ = StorageLocation.objects.get_or_create(
                            barcode=f'{wh.code}-{zone}-R{rack:02d}-S{shelf:02d}',
                            defaults={'warehouse': wh, 'zone': zone, 'aisle': '1', 'rack': f'R{rack:02d}',
                                      'shelf': f'S{shelf:02d}', 'position': '1',
                                      'max_weight_capacity': decimal.Decimal('500.00')},
                        )
                        locations.append(loc)
        wh1_locs = [loc for loc in locations if loc.warehouse_id == wh1.id]

        now = timezone.now()
        today = now.date()
        for i, product in enumerate(products):
            for b in range(1 if i % 3 else 2):
                expiry = None
                if product.is_perishable:
                    # Har ikkinchi tez buziladigan partiya — muddati 3-6 kun ichida tugaydi (dashboard ogohlantirishi)
                    expiry = today + timedelta(days=rnd.randint(3, 6) if (i + b) % 2 == 0 else rnd.randint(60, 300))
                InventoryBatch.objects.get_or_create(
                    product=product, batch_number=f'BATCH-{product.sku}-{b + 1:03d}',
                    defaults={
                        'location': wh1_locs[(i * 2 + b) % len(wh1_locs)],
                        'quantity_on_hand': rnd.randint(25, 180),
                        'quantity_reserved': 0,
                        'expiry_date': expiry,
                        'condition': 'available',
                        'received_at': now - timedelta(days=rnd.randint(1, 20)),
                    },
                )
        return products, wh1, wh2, locations

    # ── 14 kunlik harakatlar (dashboard grafigi uchun) ────────────────────────
    def _movements(self, rnd, products, admin):
        if StockMovement.objects.filter(reference=DEMO_REF).exists():
            return
        now = timezone.now()
        for days_ago in range(13, -1, -1):
            for mtype, count in (('inbound', rnd.randint(2, 5)), ('outbound', rnd.randint(1, 4))):
                for _ in range(count):
                    product = rnd.choice(products)
                    batch = product.inventory_batches.first()
                    mv = StockMovement.objects.create(
                        product=product, batch=batch, quantity=rnd.randint(3, 40), movement_type=mtype,
                        to_location=batch.location if (batch and mtype == 'inbound') else None,
                        from_location=batch.location if (batch and mtype == 'outbound') else None,
                        reference=DEMO_REF, performed_by=admin,
                    )
                    when = now - timedelta(days=days_ago, hours=rnd.randint(0, 8), minutes=rnd.randint(0, 59))
                    StockMovement.objects.filter(pk=mv.pk).update(created_at=when)

    # ── Kirim yetkazmalari ───────────────────────────────────────────────────
    def _inbound(self, rnd, products, wh, admin):
        suppliers = []
        for name, tax, person, phone in [
            ('Samsung Uzbekistan', '302345678', 'Kim Jong', '+998712345678'),
            ('Artel Electronics', '303456789', 'Rustam Aliyev', '+998712223344'),
            ('Textile Group', '304567890', 'Gulnora Sobirova', '+998712556677'),
        ]:
            sup, _ = Supplier.objects.get_or_create(
                name=name, defaults={'tax_number': tax, 'contact_person': person, 'phone': phone, 'address': 'Toshkent'},
            )
            suppliers.append(sup)
        receiver = User.objects.filter(username='receiver1').first()
        now = timezone.now()
        plan = [
            ('SHP-DEMO-001', 'expected', now + timedelta(days=1), None),
            ('SHP-DEMO-002', 'expected', now + timedelta(days=3), None),
            ('SHP-DEMO-003', 'arrived', now - timedelta(hours=5), now - timedelta(hours=2)),
            ('SHP-DEMO-004', 'completed', now - timedelta(days=4), now - timedelta(days=4)),
        ]
        for n, (number, status, expected, arrived) in enumerate(plan):
            if InboundShipment.objects.filter(shipment_number=number).exists():
                continue
            shipment = InboundShipment.objects.create(
                shipment_number=number, supplier=suppliers[n % len(suppliers)], warehouse=wh, status=status,
                expected_arrival=expected, arrived_at=arrived,
                received_at=arrived if status == 'completed' else None,
                receiver=receiver if status == 'completed' else None, created_by=admin,
            )
            for product in rnd.sample(products, 3):
                qty = rnd.randint(10, 60)
                InboundItem.objects.create(
                    shipment=shipment, product=product, expected_quantity=qty,
                    received_quantity=qty if status == 'completed' else 0,
                )

    # ── Buyurtmalar (yaratilgan va jo'natilgan) ──────────────────────────────
    def _orders(self, rnd, products, wh, admin):
        now = timezone.now()
        plan = [
            ('ORD-DEMO-001', 'created', 'normal', None),
            ('ORD-DEMO-002', 'created', 'high', now + timedelta(days=2)),
            ('ORD-DEMO-003', 'shipped', 'normal', now - timedelta(days=1)),
            ('ORD-DEMO-004', 'shipped', 'urgent', now - timedelta(days=2)),
        ]
        for n, (number, status, priority, deadline) in enumerate(plan):
            if OutboundOrder.objects.filter(order_number=number).exists():
                continue
            product = products[(n * 3) % len(products)]
            order = OutboundOrder.objects.create(
                order_number=number, sales_model='FBW', seller=product.seller, warehouse=wh, status=status,
                priority=priority, destination=DESTINATIONS[n % len(DESTINATIONS)], created_by=admin, deadline=deadline,
            )
            OrderItem.objects.create(
                order=order, product=product, requested_quantity=rnd.randint(1, 4),
                picked_quantity=0, is_picked=status == 'shipped',
            )
            if status == 'shipped':
                OrderItem.objects.filter(order=order).update(picked_quantity=1)
                Package.objects.create(
                    package_number=f'PKG-{number}', order=order, barcode=f'PKG{n:05d}DEMO', status='shipped',
                    packed_at=now - timedelta(days=n), shipped_at=now - timedelta(days=n) + timedelta(hours=3),
                    destination=order.destination,
                )

    # ── Qaytarishlar ─────────────────────────────────────────────────────────
    def _returns(self, rnd, products, admin):
        if ReturnRecord.objects.filter(reason__startswith='[demo]').exists():
            return
        shipped = OutboundOrder.objects.filter(order_number__startswith='ORD-DEMO-', status='shipped').first()
        for reason, condition in [
            ("[demo] O'lcham to'g'ri kelmadi", 'sellable'),
            ('[demo] Qadoq shikastlangan', 'damaged'),
            ("[demo] Mijoz fikrini o'zgartirdi", 'sellable'),
        ]:
            ReturnRecord.objects.create(
                original_order=shipped, product=rnd.choice(products), quantity=1, reason=reason,
                condition=condition, received_by=admin,
            )
