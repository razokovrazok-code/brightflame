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
