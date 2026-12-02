from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User

from .demo import SHIPMENT_COUNT, reset_demo_data
from .models import Driver, PickupPoint, Shipment, Vehicle


class DeliveryTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user('boss', password='x-Test-12345', role='admin')
        self.picker = User.objects.create_user('pick', password='x-Test-12345', role='picker')
        self.client.force_login(self.admin)

    def test_code_sequence(self):
        a = Shipment.objects.create(title='A', destination='X')
        b = Shipment.objects.create(title='B', destination='Y')
        self.assertEqual(a.code, 'SH-1001')
        self.assertEqual(b.code, 'SH-1002')

    def test_is_late_and_filter(self):
        past = timezone.now() - timedelta(hours=2)
        late = Shipment.objects.create(title='L', destination='X', deadline=past)
        Shipment.objects.create(title='D', destination='X', deadline=past, status='delivered')
        self.assertTrue(late.is_late)
        r = self.client.get(reverse('delivery:shipment_list'), {'late': '1'})
        self.assertEqual(list(r.context['shipments']), [late])
        self.assertEqual(r.context['stats']['late'], 1)

    def test_delivered_at_set_and_cleared(self):
        s = Shipment.objects.create(title='A', destination='X', status='delivered')
        self.assertIsNotNone(s.delivered_at)
        s.status = 'in_transit'
        s.save()
        self.assertIsNone(s.delivered_at)

    def test_create_sets_registered_by(self):
        r = self.client.post(reverse('delivery:shipment_create'), {
            'title': 'Televizor', 'category': 'Elektronika', 'destination': 'Toshkent', 'status': 'new',
        })
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Shipment.objects.get().registered_by, self.admin)

    def test_assigned_requires_driver(self):
        r = self.client.post(reverse('delivery:shipment_create'), {
            'title': 'X', 'category': 'Boshqa', 'destination': 'Y', 'status': 'assigned',
        })
        self.assertEqual(r.status_code, 200)
        self.assertIn('driver', r.context['form'].errors)

    def test_status_advance(self):
        d = Driver.objects.create(full_name='Ali')
        s = Shipment.objects.create(title='A', destination='X', status='assigned', driver=d)
        self.client.post(reverse('delivery:shipment_status', args=[s.pk]))
        s.refresh_from_db()
        self.assertEqual(s.status, 'in_transit')

    def test_demo_reset_is_idempotent_and_keeps_real_data(self):
        real = Shipment.objects.create(title='Real', destination='X')
        reset_demo_data(self.admin)
        reset_demo_data(self.admin)
        self.assertEqual(Shipment.objects.filter(is_demo=True).count(), SHIPMENT_COUNT)
        self.assertTrue(Shipment.objects.filter(pk=real.pk).exists())
        self.assertEqual(Driver.objects.filter(is_demo=True).count(), Vehicle.objects.filter(is_demo=True).count())
        self.assertTrue(PickupPoint.objects.exists())

    def test_demo_reset_admin_only(self):
        self.client.force_login(self.picker)
        r = self.client.post(reverse('delivery:demo_reset'))
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Shipment.objects.exists())

    def test_pages_render(self):
        reset_demo_data(self.admin)
        s = Shipment.objects.first()
        for name, args in [
            ('delivery:shipment_list', []), ('delivery:shipment_create', []), ('delivery:shipment_update', [s.pk]),
            ('delivery:shipment_delete', [s.pk]), ('delivery:driver_list', []), ('delivery:driver_create', []),
            ('delivery:vehicle_list', []), ('delivery:vehicle_create', []), ('delivery:point_create', []),
        ]:
            r = self.client.get(reverse(name, args=args))
            self.assertEqual(r.status_code, 200, name)

    def test_category_tabs(self):
        Shipment.objects.create(title='A', destination='X', category='Kiyim')
        Shipment.objects.create(title='B', destination='X', category='Kiyim', status='delivered')
        Shipment.objects.create(title='C', destination='X', category='Sport')
        url = reverse('delivery:shipment_list')
        r = self.client.get(url, {'category': 'Kiyim'})
        self.assertEqual(len(r.context['shipments']), 2)
        tabs = {t['value']: t['count'] for t in r.context['category_tabs']}
        self.assertEqual(tabs, {'Kiyim': 2, 'Sport': 1})  # bo'sh kategoriyalar yashirin
        self.assertEqual(r.context['category_total'], 3)
        # Tab sonlari boshqa filtrlarni hisobga oladi
        r = self.client.get(url, {'status': 'new'})
        tabs = {t['value']: t['count'] for t in r.context['category_tabs']}
        self.assertEqual(tabs, {'Kiyim': 1, 'Sport': 1})

    def test_picker_forbidden(self):
        self.client.force_login(self.picker)
        self.assertEqual(self.client.get(reverse('delivery:shipment_list')).status_code, 403)
