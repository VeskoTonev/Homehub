from decimal import Decimal
from django.shortcuts import get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import IntegrityError, transaction
from django.db.models import DecimalField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, DeleteView, ListView, UpdateView

from accounts.mixins import BuildingManagerRequiredMixin
from buildings.models import Apartment, ApartmentMembership
from fees.forms import MonthlyFeeForm, PaymentCreateForm
from fees.models import MonthlyFee, Payment

# Create your views here.

def user_can_access_apartment(user,apartment):
    if not user.is_authenticated or not apartment:
        return False
    if user.is_superuser:
        return True
    if apartment.building.manager_id == user.id:
        return True
    return ApartmentMembership.objects.filter(
        user = user,
        apartment = apartment,
        is_active = True
    ).exists()

class MonthlyFeeAccessMixin(LoginRequiredMixin,UserPassesTestMixin):

    def test_func(self):
        fee = self.get_object()
        return user_can_access_apartment(self.request.user, fee.apartment)

class MonthlyFeeListView(LoginRequiredMixin, ListView):
    model = MonthlyFee
    template_name = 'fees/fee_list.html'
    context_object_name = 'fees'

    def get_queryset(self):
        user = self.request.user
        approved_payments_subquery = (
            Payment.objects.filter(
                monthly_fee = OuterRef('pk'),
                status = Payment.StatusChoices.APPROVED,
            ).values('monthly_fee').annotate(total_paid=Sum('amount')).values('total_paid')
        )

        qs = MonthlyFee.objects.select_related('apartment','apartment__building').annotate(
            paid_amount = Coalesce(
                Subquery(
                    approved_payments_subquery,
                    output_field= DecimalField(max_digits=10,decimal_places=2)
                ),
                Value(Decimal('0.00')),
                output_field= DecimalField(max_digits=10,decimal_places=2)
            )
        )

        if not user.is_superuser:
            if user.groups.filter(name='Building Managers').exists():
                qs = qs.filter(apartment__building__manager=user)
            else:
                active_apartment_ids = ApartmentMembership.objects.filter(
                    user = user,
                    is_active = True
                ).values_list('apartment_id',flat=True)
                qs = qs.filter(apartment_id__in=active_apartment_ids)

        apartment_id = self.request.GET.get('apartment')
        if apartment_id:
            qs = qs.filter(apartment_id=apartment_id)

        billing_month = self.request.GET.get('billing_month')
        if billing_month:
            qs = qs.filter(billing_month=billing_month)

        sort = self.request.GET.get('sort')
        if sort in ['due_date','-due_date','billing_month','-billing_month','amount_due','-amount_due']:
            qs = qs.order_by(sort)
        else:
            qs = qs.order_by('-billing_month','-id')
        return qs

    def get_context_data(self,**kwargs):
        context = super().get_context_data(**kwargs)
        fees_with_balance = []
        total_due = Decimal('0.00')
        total_paid = Decimal('0.00')
        total_remaining = Decimal('0.00')

        for fee in context['fees']:
            remaining = max(fee.amount_due - fee.paid_amount, Decimal('0.00'))
            fee.remaining_balance = remaining
            fees_with_balance.append(fee)

            total_due += fee.amount_due
            total_paid += fee.paid_amount
            total_remaining += remaining

        context['fees'] = fees_with_balance
        context['total_due'] = total_due
        context['total_paid'] = total_paid
        context['total_remaining'] = total_remaining

        fee_ids = [f.pk for f in fees_with_balance]
        context['payments_history'] = (
            Payment.objects.filter(monthly_fee_id__in=fee_ids)
            .select_related('monthly_fee','monthly_fee__apartment','recorded_by')
            .order_by('-paid_at','-id')[:25]
        )
        return context

class MonthlyFeeDetailView(MonthlyFeeAccessMixin,DetailView):
    model = MonthlyFee
    template_name = 'fees/fee_detail.html'
    context_object_name = 'fee'

    def get_queryset(self):
        return (
            super().get_queryset().select_related(
                'apartment','apartment__building'
            ).prefetch_related('payments__recorded_by')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fee = self.object
        payments = fee.payments.order_by('-paid_at','-id')
        paid_amount = sum(
            (p.amount for p in payments if p.status == Payment.StatusChoices.APPROVED), Decimal('0.00')
        )
        remaining_balance = max(fee.amount_due - paid_amount, Decimal('0.00'))

        context['payments'] = payments
        context['paid_amount'] = paid_amount
        context['remaining_balance'] = remaining_balance
        return context

class MonthlyFeeCreateView(BuildingManagerRequiredMixin, CreateView):
    model = MonthlyFee
    form_class = MonthlyFeeForm
    template_name = 'fees/fee_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.apartment = None
        if 'apartment_pk' in kwargs:
            self.apartment = get_object_or_404(Apartment,pk=kwargs['apartment_pk'])
        return super().dispatch(request,*args,**kwargs)

    def get_allowed_apartment(self):
        qs = Apartment.objects.select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['allowed_apartments'] = self.get_allowed_apartment()
        if self.apartment:
            kwargs['fixed_apartment'] = self.apartment
        return kwargs

    def form_valid(self, form):
        target_apartment = self.apartment or form.cleaned_data.get('apartment')
        if not target_apartment:
            form.add_error('apartment','Please select an apartment')
            return self.form_invalid(form)

        if(
            not self.request.user.is_superuser
            and target_apartment.building.manager_id != self.request.user.id
        ):
            form.add_error(None,'You do not have permission to create taxes for this apartment.')
            return self.form_invalid(form)

        form.instance.apartment = target_apartment

        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, ' Tax for this apartment have already been created.')
            return self.form_invalid(form)


    def get_success_url(self):
        return reverse('fees:fee_detail', kwargs={'pk':self.object.pk})


class MonthlyFeeUpdateView(BuildingManagerRequiredMixin,MonthlyFeeAccessMixin, UpdateView):
    model = MonthlyFee
    form_class = MonthlyFeeForm
    template_name = 'fees/fee_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('apartment','apartment__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        qs = Apartment.objects.select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        kwargs['allowed_apartments'] = qs
        return kwargs

    def get_success_url(self):
        return reverse('fees:fee_detail', kwargs={'pk': self.object.pk})

class MonthlyFeeDeleteView(BuildingManagerRequiredMixin,MonthlyFeeAccessMixin, DeleteView):
    model = MonthlyFee
    template_name = 'fees/fee_confirm_delete.html'
    success_url = reverse_lazy('fees:fee_list')

    def get_queryset(self):
        qs = super().get_queryset().select_related('apartment','apartment__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(apartment__building__manager=self.request.user)
        return qs

class PaymentCreateView(LoginRequiredMixin, CreateView):
    model = Payment
    form_class = PaymentCreateForm
    template_name = 'fees/payment_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.fee = None
        if 'fee_pk' in kwargs:
            self.fee = get_object_or_404(
                MonthlyFee.objects.select_related('apartment','apartment__building'),pk=kwargs['fee_pk']
            )
            if not user_can_access_apartment(request.user, self.fee.apartment):
                return self.handle_no_permission()
        return super().dispatch(request,*args,**kwargs)

    def get_allowed_fees(self):
        user = self.request.user
        qs = MonthlyFee.objects.select_related('apartment','apartment__building')
        if user.is_superuser:
            return qs
        if user.groups.filter(name='Building Managers').exists():
            return qs.filter(apartment__building__manager=user)
        active_apartment_ids = ApartmentMembership.objects.filter(
            user = user,
            is_active=True
        ).values_list('apartment_id',flat=True)
        return qs.filter(apartment_id__in=active_apartment_ids)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['allowed_fees'] = self.get_allowed_fees()
        if self.fee:
            kwargs['fixed_fee'] = self.fee
        return kwargs

    def form_valid(self,form):
        target_fee = self.fee or form.cleaned_data.get('monthly_fee')
        if not target_fee or not user_can_access_apartment(self.request.user, target_fee.apartment):
            form.add_error('monthly_fee', 'You do not have permission to chosen monthly taxes.')
            return self.form_invalid(form)
        form.instance.monthly_fee = self.target_fee
        form.instance.recorded_by = self.request.user

        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error('reference_number', 'This reference number already exists.')
            return self.form_invalid(form)

    def get_success_url(self):
        return reverse('fees:fee_detail', kwargs={'pk': self.object.monthly_fee.pk})
















