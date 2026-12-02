from django.contrib import admin

from .models import Driver, PickupPoint, Shipment, Vehicle


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'category', 'status', 'point', 'driver', 'vehicle', 'deadline', 'is_demo')
    list_filter = ('status', 'category', 'point', 'is_demo')
    search_fields = ('code', 'title', 'destination')
    readonly_fields = ('code', 'created_at', 'updated_at', 'delivered_at')


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'license_number', 'is_active', 'is_demo')
    search_fields = ('full_name', 'phone')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('plate_number', 'model', 'vehicle_type', 'driver', 'is_active', 'is_demo')
    search_fields = ('plate_number', 'model')


@admin.register(PickupPoint)
class PickupPointAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'is_active', 'is_demo')
