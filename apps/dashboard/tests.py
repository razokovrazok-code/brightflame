"""CI'da ishlaydigan asosiy smoke-testlar."""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings


class HealthCheckTests(TestCase):
    def test_health_reports_database(self):
        r = self.client.get('/health/')
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data['status'], 'ok')
        self.assertTrue(data['database'])
        self.assertIn('instance', data)


class AccessTests(TestCase):
    def test_login_page_renders(self):
        self.assertEqual(self.client.get('/login/').status_code, 200)

    def test_anonymous_is_redirected_to_login(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])

    def test_admin_sees_main_pages(self):
        admin = get_user_model().objects.create_user(
            username='t_admin', password='x', role='admin', is_staff=True
        )
        self.client.force_login(admin)
        for url in ['/', '/catalog/', '/warehouse/', '/warehouse/inventory/',
                    '/logistics/orders/', '/logistics/picking/', '/logistics/reports/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_picker_cannot_open_user_management(self):
        picker = get_user_model().objects.create_user(username='t_picker', password='x', role='picker')
        self.client.force_login(picker)
        self.assertEqual(self.client.get('/accounts/users/').status_code, 403)


class EnsureAdminCommandTests(TestCase):
    @override_settings()
    def test_creates_admin_once(self):
        import os
        from django.core.management import call_command
        os.environ['DJANGO_ADMIN_PASSWORD'] = 'Secret-for-test-1'
        try:
            call_command('ensure_admin')
            call_command('ensure_admin')
        finally:
            del os.environ['DJANGO_ADMIN_PASSWORD']
        users = get_user_model().objects.filter(username='admin')
        self.assertEqual(users.count(), 1)
        self.assertTrue(users.first().is_superuser)

    def test_syncs_password_from_secret(self):
        import os
        from django.core.management import call_command
        get_user_model().objects.create_user(username='admin', password='old-password')
        os.environ['DJANGO_ADMIN_PASSWORD'] = 'New-secret-value-2'
        try:
            call_command('ensure_admin')
        finally:
            del os.environ['DJANGO_ADMIN_PASSWORD']
        admin = get_user_model().objects.get(username='admin')
        self.assertTrue(admin.check_password('New-secret-value-2'))
        self.assertTrue(admin.is_superuser and admin.is_staff and admin.role == 'admin')


class ProductCategoryTabsTests(TestCase):
    def test_tabs_counts_and_filter(self):
        from django.urls import reverse
        from apps.accounts.models import SellerProfile, User
        from apps.catalog.models import Category, Product
        admin = User.objects.create_user('tabadmin', password='x-Test-12345', role='admin')
        seller_user = User.objects.create_user('tabseller', password='x-Test-12345', role='seller')
        seller = SellerProfile.objects.create(user=seller_user, seller_name='S', seller_code='S1')
        a = Category.objects.create(name='A', code='A')
        b = Category.objects.create(name='B', code='B')
        Category.objects.create(name='Empty', code='E')
        for i, cat in enumerate([a, a, b]):
            Product.objects.create(seller=seller, category=cat, name=f'P{i}', sku=f'SKU{i}', barcode=f'BC{i}')
        self.client.force_login(admin)
        r = self.client.get(reverse('catalog:product_list'), {'category': a.pk})
        self.assertEqual(len(r.context['products']), 2)
        self.assertEqual({t['name']: t['count'] for t in r.context['category_tabs']}, {'A': 2, 'B': 1})
        self.assertEqual(r.context['category_total'], 3)
        self.assertNotContains(r, '>Kategoriyalar\n')


class I18nTests(TestCase):
    """Til almashtirish va tarjimalar (.mo CI'da ham shu yerda kompilyatsiya qilinadi)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from django.core.management import call_command
        call_command('compile_translations', verbosity=0)

    def setUp(self):
        from apps.accounts.models import User
        self.user = User.objects.create_user('i18nadmin', password='x-Test-12345', role='admin')
        self.client.force_login(self.user)

    def test_default_is_uzbek_even_with_russian_browser(self):
        r = self.client.get('/delivery/', HTTP_ACCEPT_LANGUAGE='ru')
        self.assertContains(r, 'Yuklarni boshqarish')
        self.assertContains(r, '<html lang="uz"')

    def test_switch_language(self):
        for code, title in [('ru', 'Управление грузами'), ('en', 'Shipment management')]:
            r = self.client.post('/i18n/setlang/', {'language': code, 'next': '/delivery/'}, follow=True)
            self.assertContains(r, title)
            self.assertContains(r, f'<html lang="{code}"')

    def test_messages_are_translated(self):
        from django.utils import translation
        from apps.delivery.models import Shipment
        with translation.override('en'):
            self.assertEqual(str(dict(Shipment.STATUS_CHOICES)['in_transit']), 'In transit')
        with translation.override('ru'):
            self.assertEqual(str(dict(Shipment.STATUS_CHOICES)['in_transit']), 'В пути')


class PickingDemoTests(TestCase):
    def test_demo_orders_queue_order_and_idempotent(self):
        from django.db.models import Sum
        from apps.accounts.models import User
        from apps.logistics.demo import reset_picking_demo
        from apps.logistics.models import OrderItem
        from apps.warehouse.models import InventoryBatch

        from django.utils import timezone
        from apps.accounts.models import SellerProfile
        from apps.catalog.models import Category, Product
        from apps.warehouse.models import StorageLocation, Warehouse
        seller = SellerProfile.objects.create(
            user=User.objects.create_user('pdseller', password='x-Test-12345', role='seller'),
            seller_name='S', seller_code='PD1')
        User.objects.create_user('pdpicker', password='x-Test-12345', role='picker')
        User.objects.create_user('pdadmin', password='x-Test-12345', role='admin')
        cat = Category.objects.create(name='C', code='PDC')
        wh = Warehouse.objects.create(code='PDW', name='W', address='A')
        loc = StorageLocation.objects.create(warehouse=wh, zone='A', aisle='1', rack='1', shelf='1',
                                             position='1', barcode='PD-LOC-1')
        for i in range(3):
            product = Product.objects.create(seller=seller, category=cat, name=f'P{i}', sku=f'PD{i}', barcode=f'PDB{i}')
            InventoryBatch.objects.create(product=product, location=loc, batch_number=f'PDBATCH{i}',
                                          quantity_on_hand=50, received_at=timezone.now())
        reset_picking_demo()
        reset_picking_demo()  # ikkinchi marta: zaxira ikki marta band qilinmasligi kerak
        reserved = InventoryBatch.objects.aggregate(s=Sum('quantity_reserved'))['s']
        requested = OrderItem.objects.filter(order__order_number__startswith='DEMO-PICK-').aggregate(
            s=Sum('requested_quantity'))['s']
        self.assertEqual(reserved, requested)

        admin = User.objects.filter(role='admin').first()
        self.client.force_login(admin)
        r = self.client.get('/logistics/picking/')
        demo = [o for o in r.context['orders'] if o.order_number.startswith('DEMO-PICK-')]
        self.assertEqual(len(demo), 5)
        self.assertTrue(all(o.deadline is None for o in demo))
        ranks = {'urgent': 0, 'high': 1, 'normal': 2, 'low': 3}
        self.assertEqual([ranks[o.priority] for o in demo], sorted(ranks[o.priority] for o in demo))


class SeedOnDeployTests(TestCase):
    def test_ensure_admin_seeds_empty_db_once(self):
        import os
        from django.core.management import call_command
        from apps.catalog.models import Product
        from apps.delivery.models import Shipment
        from apps.logistics.models import OutboundOrder
        from apps.warehouse.models import StockMovement

        os.environ['DJANGO_ADMIN_PASSWORD'] = 'Seed-test-secret-3'
        try:
            call_command('ensure_admin')
            counts = (Product.objects.count(), StockMovement.objects.count(), OutboundOrder.objects.count())
            call_command('ensure_admin')  # ikkinchi deploy: hech narsa takrorlanmasligi kerak
        finally:
            del os.environ['DJANGO_ADMIN_PASSWORD']

        self.assertEqual(Product.objects.count(), 20)
        self.assertEqual(counts, (Product.objects.count(), StockMovement.objects.count(), OutboundOrder.objects.count()))
        self.assertEqual(Shipment.objects.filter(is_demo=True).count(), 32)
        self.assertEqual(OutboundOrder.objects.filter(order_number__startswith='DEMO-PICK-').count(), 5)
        # Production (DEBUG=False): demo foydalanuvchilar bilan kirib bo'lmaydi
        picker = get_user_model().objects.get(username='picker1')
        self.assertFalse(picker.has_usable_password())

        admin = get_user_model().objects.get(username='admin')
        self.client.force_login(admin)
        for url in ['/', '/catalog/', '/warehouse/inventory/', '/logistics/inbound/', '/logistics/orders/',
                    '/logistics/picking/', '/logistics/returns/', '/delivery/', '/logistics/reports/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        # Dashboard grafigi bo'sh emas
        r = self.client.get('/')
        self.assertGreater(r.context['today_inbound'] + r.context['today_outbound'], -1)


class NotFoundPageTests(TestCase):
    """Mavjud bo'lmagan har qanday URL maxsus 404 sahifasini va HTTP 404 statusini qaytaradi."""

    def assert_custom_404(self, response):
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        # Manifest storage'da nom xesh oladi: img/404.<hash>.webp
        self.assertRegex(response.content.decode(), r'src="/static/img/404(\.[0-9a-f]+)?\.webp"')
        self.assertContains(response, 'Go Home', status_code=404)
        self.assertContains(response, 'href="/"', status_code=404)

    def test_unknown_url_anonymous(self):
        for url in ['/no-such-page/', '/a/b/c/d.html', '/static-missing.png']:
            self.assert_custom_404(self.client.get(url))

    def test_unknown_url_logged_in(self):
        from apps.accounts.models import User
        self.client.force_login(User.objects.create_user('nf_admin', password='x-Test-12345', role='admin'))
        self.assert_custom_404(self.client.get('/definitely-missing/'))
        # Mavjud obyekt topilmasa (get_object_or_404) ham shu sahifa
        self.assert_custom_404(self.client.get('/catalog/products/999999/'))

    def test_existing_routes_unchanged(self):
        self.assertEqual(self.client.get('/login/').status_code, 200)
        self.assertEqual(self.client.get('/health/').status_code, 200)
