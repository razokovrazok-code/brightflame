from django.urls import path

from . import views

app_name = 'delivery'

urlpatterns = [
    path('', views.ShipmentListView.as_view(), name='shipment_list'),
    path('create/', views.ShipmentCreateView.as_view(), name='shipment_create'),
    path('<int:pk>/edit/', views.ShipmentUpdateView.as_view(), name='shipment_update'),
    path('<int:pk>/delete/', views.ShipmentDeleteView.as_view(), name='shipment_delete'),
    path('<int:pk>/status/', views.ShipmentStatusView.as_view(), name='shipment_status'),

    path('drivers/', views.DriverListView.as_view(), name='driver_list'),
    path('drivers/create/', views.DriverCreateView.as_view(), name='driver_create'),
    path('drivers/<int:pk>/edit/', views.DriverUpdateView.as_view(), name='driver_update'),
    path('drivers/<int:pk>/delete/', views.DriverDeleteView.as_view(), name='driver_delete'),

    path('vehicles/', views.VehicleListView.as_view(), name='vehicle_list'),
    path('vehicles/create/', views.VehicleCreateView.as_view(), name='vehicle_create'),
    path('vehicles/<int:pk>/edit/', views.VehicleUpdateView.as_view(), name='vehicle_update'),
    path('vehicles/<int:pk>/delete/', views.VehicleDeleteView.as_view(), name='vehicle_delete'),

    path('points/create/', views.PointCreateView.as_view(), name='point_create'),
    path('demo/reset/', views.DemoResetView.as_view(), name='demo_reset'),
]
