from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.urls import reverse,reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView,DeleteView,DetailView,ListView,UpdateView

from accounts.mixins import BuildingManagerRequiredMixin
from buildings.models import Apartment,ApartmentMembership
from repairs.forms import  RepairRequestCreateForm, RepairRequestUpdateForm
from repairs.models import RepairRequest

# Create your views here.

def user_can_view_repair(user,repair):
    if not user.is_authenticated or not repair:
        return False
    if user.is_superuser:
        return True
    if repair.submitted_by_id == user.id:
        return True
    if repair.apartment.building.manager_id == user.id:
        return True
    return ApartmentMembership.objects.filter(
        user = user,
        apartment = repair.apartment,
        is_active = True
    ).exists()


def user_can_manage_repair(user,repair):
    if not user.is_authenticated or not repair:
        return False
    if user.is_superuser:
        return True
    return(
        user.groups.filter(name='Building Managers').exists()
        and repair.apartment.building.manager_id == user.id
    )


class RepairViewAccessMixin(LoginRequiredMixin, UserPassesTestMixin):

    def test_func(self):
        return user_can_view_repair(self.request.user, self.get_object())


class RepairManageAccessMixin( BuildingManagerRequiredMixin, UserPassesTestMixin):

    def test_func(self):
        return user_can_manage_repair(self.request.user, self.get_object())


class RepairRequestListView(LoginRequiredMixin, ListView):

    model = RepairRequest
    template_name = 'repairs/repair_list.html'
    context_object_name = 'repairs'

    def get_queryset(self):
        user = self.request.user
        qs = RepairRequest.objects.select_related(
            'apartment',
            'apartment__building',
            'submitted_by'
        )

        if not user.is_superuser:
            if user.groups.filter(name='Building Managers').exists():
                qs = qs.filter(apartment__building__manager=user)
            else:
                active_apartment_ids = ApartmentMembership.objects.filter(
                    user = user,
                    is_active=True,
                ).values_list('apartment_id',flat=True)
                qs = qs.filter(
                    Q(submitted_by=user) | Q(apartment_id__in=active_apartment_ids)
                ).distinct()

            status = self.request.GET.get('status')
            if status in RepairRequest.StatusChoices.values:
                qs = qs.filter(status=status)

            category = self.request.GET.get('category')
            if category in RepairRequest.CategoryChoices.values:
                qs = qs.filter(category=category)

            priority = self.request.GET.get('priority')
            if priority in RepairRequest.PriorityChoices.values:
                qs = qs.filter(priority=priority)

            sort = self.request.GET.get('sort')
            if sort in ['created_at','-created_at','priority','-priority','status','-status']:
                qs = qs.order_by(sort)
            else:
                qs = qs.order_by('-created_at','-id')

            return qs


class RepairRequestDetailView(RepairViewAccessMixin, DetailView):
    model = RepairRequest
    template_name = 'repairs/repair_detail.html'
    context_object_name = 'repair'

    def get_queryset(self):
        return (
            super().get_queryset().select_related(
                'apartment','apartment__building','submitted_by')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_manage'] = user_can_manage_repair(
            self.request.user, self.object
        )
        return context

class RepairRequestCreateView(LoginRequiredMixin, CreateView):
    model = RepairRequest
    form_class = RepairRequestCreateForm
    template_name = 'repairs/repair_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.apartment = None
        if 'apartment_pk' in kwargs:
            self.apartment = get_object_or_404(
                Apartment.objects.select_related('building'),
                pk = kwargs['apartment_pk']
            )
            is_allowed = (
                request.user.is_superuser or
                self.apartment.building.manager_id == request.user.id or
                ApartmentMembership.objects.filter(
                    user = request.user,
                    apartment = self.apartment,
                    is_active = True
                ).exists()
            )
            if not is_allowed:
                return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)


    def get_allowed_apartments(self):
        user = self.request.user
        qs = Apartment.objects.select_related('building')
        if user.is_superuser:
            return qs
        if user.groups.filter(name='Building Managers').exists():
            return qs.filter(building__manager=user)
        active_apartment_ids = ApartmentMembership.objects.filter(
                    user = user,
                    is_active=True,
                ).values_list('apartment_id',flat=True)
        return  qs.filter(id__in=active_apartment_ids).distinct()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.apartment:
            kwargs['fixed_apartment'] = self.apartment
        else:
            kwargs['allowed_apartments'] = self.get_allowed_apartments()
        return kwargs

    def form_valid(self, form):
        form.instance.submitted_by = self.request.user
        if not form.instance.status:
            form.instance.status = RepairRequest.StatusChoices.PENDING
        if self.apartment:
            form.instance.apartment = self.apartment
        form.instance.updated_at = timezone.now()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('repairs:repair_detail',kwargs={'pk':self.object.pk})


class RepairRequestUpdateView(RepairManageAccessMixin, UpdateView):
    model = RepairRequest
    form_class = RepairRequestUpdateForm
    template_name = 'repairs/repair_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related(
            'apartment',
            'apartment__building',
            'submitted_by'
        )
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs

    def form_valid(self, form):
        form.instance.updated_at = timezone.now()
        return super().form.valid(form)

    def get_success_url(self):
        return reverse('repairs:repair_detail',kwargs={'pk':self.object.pk})


class RepairRequestDeleteView(RepairManageAccessMixin, DeleteView):
    model = RepairRequest
    template_name = 'repairs/repair_confirm_delete.html'
    success_url = reverse_lazy('repairs:repair_list')

    def get_queryset(self):
        qs = super().get_queryset().select_related(
            'apartment',
            'apartment__building',
            'submitted_by'
        )
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs




