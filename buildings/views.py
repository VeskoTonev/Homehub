from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView, DeleteView

from accounts.mixins import BuildingManagerRequiredMixin
from buildings.forms import ApartmentForm,ApartmentMembershipForm,BuildingForm
from buildings.mixins import ApartmentAccessMixin
from buildings.models import Apartment, ApartmentMembership, Building
# Create your views here.

# --- Buildings ---

class BuildingListView(BuildingManagerRequiredMixin, ListView):
    model = Building
    template_name = 'buildings/building_list.html'
    context_object_name = 'buildings'

    def get_queryset(self):
        qs = super().get_queryset().select_related("manager")
        if not self.request.user.is_superuser:
            qs = qs.filter(manager=self.request.user)
        city = self.request.GET.get('city')
        if city:
            qs = qs.filter(city__icontains=city)
        order_by = self.request.GET.get('sort')
        if order_by in ['name','-name','city','floors_count','-floors_count']:
            qs = qs.order_by(order_by)
        return qs

class BuildingDetailView(BuildingManagerRequiredMixin, DetailView):
    model = Building
    template_name = 'buildings/building_detail.html'
    context_object_name = 'building'

    def get_queryset(self):
        qs = super().get_queryset().prefetch_related("apartments")
        if not self.request.user.is_superuser:
            qs = qs.filter(manager=self.request.user)
        return qs


class BuildingCreateView(BuildingManagerRequiredMixin, CreateView):
    model = Building
    form_class = BuildingForm
    template_name = 'buildings/building_form.html'
    success_url = reverse_lazy('buildings:buildings_list')

    def get_initial(self):
        initial = super().get_initial()
        initial['manager'] = self.request.user
        return initial

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


class BuildingUpdateView(BuildingManagerRequiredMixin, UpdateView):
    model = Building
    form_class = BuildingForm
    template_name = 'buildings/building_form.html'

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_superuser:
            qs = qs.filter(manager=self.request.user)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse("buildings:building_detail", kwargs={'pk':self.object.pk})


class BuildingDeleteView(BuildingManagerRequiredMixin, DeleteView):
    model = Building
    template_name = 'buildings/building_confirm_delete.html'
    success_url = reverse_lazy('buildings:buildings_list')

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.is_superuser:
            qs = qs.filter(manager=self.request.user)
        return qs


# --- Apartments ---

class ApartmentListView(BuildingManagerRequiredMixin, ListView):
    model = Apartment
    template_name = 'buildings/apartment_list.html'
    context_object_name = 'apartments'

    def get_queryset(self):
        qs = super().get_queryset().select_related("building")
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs


class ApartmentDetailView(ApartmentAccessMixin, DetailView):
    model = Apartment
    template_name = 'buildings/apartment_detail.html'
    context_object_name = 'apartment'

    def get_queryset(self):
        return super().get_queryset().select_related('building').prefetch_related('membership__user')


class ApartmentCreateView(BuildingManagerRequiredMixin, CreateView):
    model = Apartment
    form_class = ApartmentForm
    template_name = 'buildings/apartment_form.html'

    def dispatch(self,request,*args,**kwargs):
        self.building = None
        if 'building_pk' in kwargs:
            self.building = get_object_or_404(Building, pk=kwargs['building_pk'])
        return super().dispatch(request,*args,**kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.building:
            kwargs['fixed_building'] = self.building
        return kwargs

    def form_valid(self,form):
        if self.building:
            form.instance.building = self.building
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("buildings:building_detail",kwargs={'pk':self.object.building.pk})


class ApartmentUpdateView(BuildingManagerRequiredMixin, UpdateView):
    model = Apartment
    form_class = ApartmentForm
    template_name = 'buildings/apartment_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs

    def get_success_url(self):
        return reverse("buildings:apartment_detail", kwargs={'pk':self.object.pk})


class ApartmentDeleteView(BuildingManagerRequiredMixin, DeleteView):
    model = Apartment
    template_name = 'buildings/apartment_confirm_delete.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs

    def get_success_url(self):
        return reverse("buildings:building_detail", kwargs={'pk':self.object.pk})


# --- Apartment Memberships ---

class ApartmentMembershipListView(BuildingManagerRequiredMixin, ListView):
    model = ApartmentMembership
    template_name = 'buildings/membership_list.html'
    context_object_name = 'memberships'

    def get_queryset(self):
        qs = super().get_queryset().select_related('user','apartment','apartment__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs


class ApartmentMembershipCreateView(BuildingManagerRequiredMixin, CreateView):
    model = ApartmentMembership
    form_class = ApartmentMembershipForm
    template_name = 'buildings/membership_form.html'

    def dispatch(self,request,*args,**kwargs):
        self.apartment = None
        if 'apartment_pk' in kwargs:
            self.building = get_object_or_404(Apartment, pk=kwargs['apartment_pk'])
        return super().dispatch(request,*args,**kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.apartment:
            kwargs['fixed_apartment'] = self.apartment
        return kwargs

    def form_valid(self,form):
        if self.building:
            form.instance.apartment = self.apartment
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("buildings:apartment_detail",kwargs={'pk':self.object.building.pk})

class ApartmentMembershipUpdateView(BuildingManagerRequiredMixin, UpdateView):
    model = ApartmentMembership
    form_class = ApartmentMembershipForm
    template_name = 'buildings/membership_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('apartment__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs

    def get_success_url(self):
        return reverse("buildings:apartment_detail", kwargs={'pk':self.object.pk})


class ApartmentMembershipDeleteView(BuildingManagerRequiredMixin, DeleteView):
    model = ApartmentMembership
    template_name = 'buildings/membership_confirm_delete.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('apartment__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs

    def get_success_url(self):
        return reverse("buildings:apartment_detail", kwargs={'pk':self.object.pk})

