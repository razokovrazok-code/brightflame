from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class PickupPoint(models.Model):
    """Yuk olib ketiladigan punkt (filial / topshirish punkti)."""
    name = models.CharField(max_length=150, unique=True, verbose_name=_('Nomi'))
    address = models.CharField(max_length=255, blank=True, verbose_name=_('Manzil'))
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))
    is_demo = models.BooleanField(default=False, editable=False)

    class Meta:
        verbose_name = _('Punkt')
        verbose_name_plural = _('Punktlar')
        ordering = ['name']

    def __str__(self):
        return self.name


class Driver(models.Model):
    full_name = models.CharField(max_length=150, verbose_name=_('F.I.Sh.'))
    phone = models.CharField(max_length=30, blank=True, verbose_name=_('Telefon'))
    license_number = models.CharField(max_length=30, blank=True, verbose_name=_('Guvohnoma raqami'))
    note = models.CharField(max_length=255, blank=True, verbose_name=_('Izoh'))
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))
    is_demo = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Haydovchi')
        verbose_name_plural = _('Haydovchilar')
        ordering = ['full_name']

    def __str__(self):
        return self.full_name


class Vehicle(models.Model):
    TYPE_CHOICES = [
        ('van', _('Furgon')),
        ('truck', _('Yuk mashinasi')),
        ('car', _('Yengil avtomobil')),
        ('moto', _('Mototsikl')),
    ]

    plate_number = models.CharField(max_length=20, unique=True, verbose_name=_('Davlat raqami'))
    model = models.CharField(max_length=100, blank=True, verbose_name=_('Rusumi'))
    vehicle_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='van', verbose_name=_('Turi'))
    capacity_kg = models.PositiveIntegerField(default=1000, verbose_name=_("Sig'imi (kg)"))
    driver = models.ForeignKey(
        Driver, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='vehicles', verbose_name=_('Biriktirilgan haydovchi'),
    )
    is_active = models.BooleanField(default=True, verbose_name=_('Faol'))
    is_demo = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Transport vositasi')
        verbose_name_plural = _('Transport vositalari')
        ordering = ['plate_number']

    def __str__(self):
        return self.plate_number


class Shipment(models.Model):
    CATEGORY_CHOICES = [
        ('Kiyim', _('Kiyim')),
        ('Poyabzal', _('Poyabzal')),
        ('Elektronika', _('Elektronika')),
        ('Maishiy texnika', _('Maishiy texnika')),
        ('Uy va oshxona', _('Uy va oshxona')),
        ("Go'zallik", _("Go'zallik")),
        ('Bolalar tovarlari', _('Bolalar tovarlari')),
        ("O'yinchoqlar", _("O'yinchoqlar")),
        ('Sport', _('Sport')),
        ('Avto ehtiyot qismlari', _('Avto ehtiyot qismlari')),
        ('Oziq-ovqat', _('Oziq-ovqat')),
        ('Boshqa', _('Boshqa')),
    ]
    STATUS_CHOICES = [
        ('new', _('Yangi')),
        ('assigned', _('Biriktirildi')),
        ('in_transit', _("Yo'lda")),
        ('delivered', _('Yetkazildi')),
        ('cancelled', _('Bekor qilindi')),
    ]
    OPEN_STATUSES = ('new', 'assigned', 'in_transit')

    code = models.CharField(max_length=20, unique=True, editable=False, verbose_name=_('ID'))
    title = models.CharField(max_length=200, verbose_name=_('Yuk'))
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, default='Boshqa', verbose_name=_('Kategoriya'))
    destination = models.CharField(max_length=255, verbose_name=_('Qayerga'))
    recipient_phone = models.CharField(max_length=30, blank=True, verbose_name=_('Qabul qiluvchi telefoni'))
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True, verbose_name=_("Og'irligi (kg)"))
    point = models.ForeignKey(
        PickupPoint, on_delete=models.PROTECT, null=True, blank=True,
        related_name='shipments', verbose_name=_('Punkt'),
    )
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='registered_shipments', verbose_name=_("Ro'yxatga oldi"),
    )
    driver = models.ForeignKey(
        Driver, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='shipments', verbose_name=_('Haydovchi'),
    )
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='shipments', verbose_name=_('Transport'),
    )
    pickup_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Olib ketish vaqti'))
    deadline = models.DateTimeField(null=True, blank=True, verbose_name=_('Yetkazish muddati'))
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='new', verbose_name=_('Holat'))
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name=_('Yetkazilgan vaqt'))
    note = models.TextField(blank=True, verbose_name=_('Izoh'))
    is_demo = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('Yuk')
        verbose_name_plural = _('Yuklar')
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['status', 'deadline'])]

    def __str__(self):
        return f'{self.code} — {self.title}'

    @property
    def is_late(self):
        return (
            self.status in self.OPEN_STATUSES
            and self.deadline is not None
            and self.deadline < timezone.now()
        )

    def save(self, *args, **kwargs):
        if self.status == 'delivered' and not self.delivered_at:
            self.delivered_at = timezone.now()
        elif self.status != 'delivered':
            self.delivered_at = None
        if not self.code:
            # Ketma-ket SH-1001, SH-1002 ... (parallel yaratishda unique constraint himoya qiladi)
            with transaction.atomic():
                last = Shipment.objects.select_for_update().order_by('-id').values_list('code', flat=True).first()
                try:
                    num = int(last.split('-')[1]) + 1 if last else 1001
                except (IndexError, ValueError):
                    num = Shipment.objects.count() + 1001
                self.code = f'SH-{num}'
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)
