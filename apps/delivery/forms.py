from django import forms

from .models import Driver, PickupPoint, Shipment, Vehicle
from django.utils.translation import gettext_lazy as _

DT_FORMAT = '%Y-%m-%dT%H:%M'


class DateTimeLocalInput(forms.DateTimeInput):
    input_type = 'datetime-local'

    def __init__(self, **kwargs):
        super().__init__(format=DT_FORMAT, **kwargs)


class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = [
            'title', 'category', 'destination', 'recipient_phone', 'weight_kg', 'point',
            'driver', 'vehicle', 'pickup_at', 'deadline', 'status', 'note',
        ]
        widgets = {
            'pickup_at': DateTimeLocalInput(),
            'deadline': DateTimeLocalInput(),
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('pickup_at', 'deadline'):
            self.fields[name].input_formats = [DT_FORMAT]
        self.fields['driver'].queryset = Driver.objects.filter(is_active=True)
        self.fields['vehicle'].queryset = Vehicle.objects.filter(is_active=True)
        self.fields['point'].queryset = PickupPoint.objects.filter(is_active=True)

    def clean(self):
        data = super().clean()
        pickup, deadline = data.get('pickup_at'), data.get('deadline')
        if pickup and deadline and deadline < pickup:
            self.add_error('deadline', _("Muddat olib ketish vaqtidan oldin bo'lishi mumkin emas."))
        if data.get('status') in ('assigned', 'in_transit') and not data.get('driver'):
            self.add_error('driver', _('Bu holat uchun haydovchi biriktirilishi kerak.'))
        return data


class DriverForm(forms.ModelForm):
    class Meta:
        model = Driver
        fields = ['full_name', 'phone', 'license_number', 'note', 'is_active']


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['plate_number', 'model', 'vehicle_type', 'capacity_kg', 'driver', 'is_active']

    def clean_plate_number(self):
        return ' '.join(self.cleaned_data['plate_number'].upper().split())


class PickupPointForm(forms.ModelForm):
    class Meta:
        model = PickupPoint
        fields = ['name', 'address', 'is_active']
