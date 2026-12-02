from django.contrib import messages
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.accounts.views import RoleRequiredMixin

from apps.logistics.demo import reset_picking_demo

from .demo import reset_demo_data
from .forms import DriverForm, PickupPointForm, ShipmentForm, VehicleForm
from .models import Driver, PickupPoint, Shipment, Vehicle
from django.utils.translation import gettext as _

VIEW_ROLES = ['admin', 'warehouse_manager', 'dispatcher', 'receiver']
EDIT_ROLES = ['admin', 'warehouse_manager', 'dispatcher']


class FormPageMixin:
    """Umumiy forma shabloni uchun sarlavha va qaytish havolasi."""
    template_name = 'delivery/form.html'
    form_title = ''
    back_url = None

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_title'] = self.form_title
        ctx['back_url'] = self.back_url
        return ctx


# ── Yuklar ────────────────────────────────────────────────────────────────────

class ShipmentListView(RoleRequiredMixin, ListView):
    allowed_roles = VIEW_ROLES
    model = Shipment
    template_name = 'delivery/shipment_list.html'
    context_object_name = 'shipments'
    paginate_by = 10

    def get_queryset(self):
        qs = Shipment.objects.select_related('point', 'driver', 'vehicle', 'registered_by')
        g = self.request.GET
        q = g.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(code__icontains=q) | Q(title__icontains=q) | Q(destination__icontains=q)
                | Q(driver__full_name__icontains=q) | Q(vehicle__plate_number__icontains=q)
            )
        if g.get('status'):
            qs = qs.filter(status=g['status'])
        if g.get('point', '').isdigit():
            qs = qs.filter(point_id=g['point'])
        if g.get('late'):
            qs = qs.filter(status__in=Shipment.OPEN_STATUSES, deadline__lt=timezone.now())
        # Tablardagi sonlar kategoriyadan tashqari barcha filtrlarni hisobga oladi
        self.base_qs = qs
        if g.get('category'):
            qs = qs.filter(category=g['category'])
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        now = timezone.now()
        stats = Shipment.objects.aggregate(
            total=Count('id'),
            open=Count('id', filter=Q(status__in=Shipment.OPEN_STATUSES)),
            in_transit=Count('id', filter=Q(status='in_transit')),
            late=Count('id', filter=Q(status__in=Shipment.OPEN_STATUSES, deadline__lt=now)),
        )
        counts = {
            row['category']: row['n']
            for row in self.base_qs.order_by().values('category').annotate(n=Count('id'))
        }
        selected_category = g.get('category', '')
        # Bo'sh kategoriyalar yashiriladi (tanlangani bundan mustasno)
        category_tabs = [
            {'value': val, 'label': label, 'count': counts.get(val, 0)}
            for val, label in Shipment.CATEGORY_CHOICES
            if counts.get(val) or val == selected_category
        ]
        params = g.copy()
        params.pop('category', None)
        params.pop('page', None)
        ctx.update({
            'category_tabs': category_tabs,
            'category_total': sum(counts.values()),
            'selected_category': selected_category,
            'tab_query': params.urlencode(),
            'q': g.get('q', ''),
            'selected_status': g.get('status', ''),
            'selected_point': g.get('point', ''),
            'late': bool(g.get('late')),
            'status_choices': Shipment.STATUS_CHOICES,
            'points': PickupPoint.objects.filter(is_active=True),
            'stats': stats,
            'can_edit': self.request.user.role in EDIT_ROLES,
        })
        return ctx


class ShipmentCreateView(RoleRequiredMixin, FormPageMixin, CreateView):
    allowed_roles = EDIT_ROLES
    model = Shipment
    form_class = ShipmentForm
    form_title = "Yangi yuk qo'shish"
    back_url = reverse_lazy('delivery:shipment_list')
    success_url = reverse_lazy('delivery:shipment_list')

    def form_valid(self, form):
        form.instance.registered_by = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, _("%(code)s yuki qo'shildi.") % {'code': self.object.code})
        return response


class ShipmentUpdateView(RoleRequiredMixin, FormPageMixin, UpdateView):
    allowed_roles = EDIT_ROLES
    model = Shipment
    form_class = ShipmentForm
    back_url = reverse_lazy('delivery:shipment_list')
    success_url = reverse_lazy('delivery:shipment_list')

    def get_context_data(self, **kwargs):
        self.form_title = f'{self.object.code} — tahrirlash'
        return super().get_context_data(**kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, _('%(code)s yangilandi.') % {'code': self.object.code})
        return response


class ShipmentDeleteView(RoleRequiredMixin, DeleteView):
    allowed_roles = ['admin', 'warehouse_manager']
    model = Shipment
    template_name = 'delivery/confirm_delete.html'
    success_url = reverse_lazy('delivery:shipment_list')

    def form_valid(self, form):
        code = self.object.code
        response = super().form_valid(form)
        messages.success(self.request, _("%(code)s o'chirildi.") % {'code': code})
        return response


class ShipmentStatusView(RoleRequiredMixin, View):
    """Jadvaldan bir bosishda holatni keyingisiga o'tkazish."""
    allowed_roles = EDIT_ROLES
    NEXT = {'new': 'assigned', 'assigned': 'in_transit', 'in_transit': 'delivered'}

    def post(self, request, pk):
        shipment = get_object_or_404(Shipment, pk=pk)
        target = request.POST.get('status')
        if target not in dict(Shipment.STATUS_CHOICES):
            target = self.NEXT.get(shipment.status)
        if not target:
            messages.info(request, _('%(code)s holatini o\'zgartirib bo\'lmaydi.') % {'code': shipment.code})
        elif target in ('assigned', 'in_transit') and not shipment.driver_id:
            messages.error(request, _('%(code)s: avval haydovchi biriktiring.') % {'code': shipment.code})
        else:
            shipment.status = target
            shipment.save()
            messages.success(request, _('%(code)s: %(status)s.') % {'code': shipment.code, 'status': shipment.get_status_display()})
        return redirect(request.POST.get('next') or 'delivery:shipment_list')


# ── Haydovchilar ──────────────────────────────────────────────────────────────

class DriverListView(RoleRequiredMixin, ListView):
    allowed_roles = VIEW_ROLES
    template_name = 'delivery/driver_list.html'
    context_object_name = 'drivers'
    paginate_by = 12

    def get_queryset(self):
        qs = Driver.objects.annotate(
            active_count=Count('shipments', filter=Q(shipments__status__in=Shipment.OPEN_STATUSES)),
            delivered_count=Count('shipments', filter=Q(shipments__status='delivered')),
        ).prefetch_related('vehicles')
        q = self.request.GET.get('q', '').strip()
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q) | Q(license_number__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['can_edit'] = self.request.user.role in EDIT_ROLES
        return ctx


class DriverCreateView(RoleRequiredMixin, FormPageMixin, CreateView):
    allowed_roles = EDIT_ROLES
    model = Driver
    form_class = DriverForm
    form_title = "Yangi haydovchi"
    back_url = reverse_lazy('delivery:driver_list')
    success_url = reverse_lazy('delivery:driver_list')


class DriverUpdateView(RoleRequiredMixin, FormPageMixin, UpdateView):
    allowed_roles = EDIT_ROLES
    model = Driver
    form_class = DriverForm
    form_title = 'Haydovchini tahrirlash'
    back_url = reverse_lazy('delivery:driver_list')
    success_url = reverse_lazy('delivery:driver_list')


class DriverDeleteView(RoleRequiredMixin, DeleteView):
    allowed_roles = ['admin', 'warehouse_manager']
    model = Driver
    template_name = 'delivery/confirm_delete.html'
    success_url = reverse_lazy('delivery:driver_list')

    def form_valid(self, form):
        if self.object.shipments.filter(status__in=Shipment.OPEN_STATUSES).exists():
            messages.error(self.request, _("Haydovchida faol yuklar bor — avval ularni boshqasiga o'tkazing."))
            return redirect('delivery:driver_list')
        return super().form_valid(form)


# ── Transport ─────────────────────────────────────────────────────────────────

class VehicleListView(RoleRequiredMixin, ListView):
    allowed_roles = VIEW_ROLES
    template_name = 'delivery/vehicle_list.html'
    context_object_name = 'vehicles'
    paginate_by = 12

    def get_queryset(self):
        qs = Vehicle.objects.select_related('driver').annotate(
            active_count=Count('shipments', filter=Q(shipments__status__in=Shipment.OPEN_STATUSES)),
        )
        g = self.request.GET
        q = g.get('q', '').strip()
        if q:
            qs = qs.filter(Q(plate_number__icontains=q) | Q(model__icontains=q) | Q(driver__full_name__icontains=q))
        if g.get('type'):
            qs = qs.filter(vehicle_type=g['type'])
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['selected_type'] = self.request.GET.get('type', '')
        ctx['type_choices'] = Vehicle.TYPE_CHOICES
        ctx['can_edit'] = self.request.user.role in EDIT_ROLES
        return ctx


class VehicleCreateView(RoleRequiredMixin, FormPageMixin, CreateView):
    allowed_roles = EDIT_ROLES
    model = Vehicle
    form_class = VehicleForm
    form_title = 'Yangi transport vositasi'
    back_url = reverse_lazy('delivery:vehicle_list')
    success_url = reverse_lazy('delivery:vehicle_list')


class VehicleUpdateView(RoleRequiredMixin, FormPageMixin, UpdateView):
    allowed_roles = EDIT_ROLES
    model = Vehicle
    form_class = VehicleForm
    form_title = 'Transportni tahrirlash'
    back_url = reverse_lazy('delivery:vehicle_list')
    success_url = reverse_lazy('delivery:vehicle_list')


class VehicleDeleteView(RoleRequiredMixin, DeleteView):
    allowed_roles = ['admin', 'warehouse_manager']
    model = Vehicle
    template_name = 'delivery/confirm_delete.html'
    success_url = reverse_lazy('delivery:vehicle_list')


# ── Punktlar ──────────────────────────────────────────────────────────────────

class PointCreateView(RoleRequiredMixin, FormPageMixin, CreateView):
    allowed_roles = ['admin', 'warehouse_manager']
    model = PickupPoint
    form_class = PickupPointForm
    form_title = 'Yangi punkt'
    back_url = reverse_lazy('delivery:shipment_list')
    success_url = reverse_lazy('delivery:shipment_list')


# ── Demo ──────────────────────────────────────────────────────────────────────

class DemoResetView(RoleRequiredMixin, View):
    allowed_roles = ['admin']

    def post(self, request):
        try:
            result = reset_demo_data(user=request.user)
            reset_picking_demo(user=request.user)
        except ProtectedError:
            messages.error(request, _("Demo ma'lumotlarni tiklab bo'lmadi: ular boshqa yozuvlarga bog'langan."))
        else:
            messages.success(
                request,
                _("Demo qayta tiklandi: %(shipments)s ta yuk, %(drivers)s ta haydovchi, %(vehicles)s ta transport.")
                % result,
            )
        return redirect('delivery:shipment_list')
