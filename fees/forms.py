from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Sum
from buildings.models import Apartment
from fees.models import MonthlyFee, Payment

class MonthlyFeeForm(forms.ModelForm):
    class Meta:
        model = MonthlyFee
        fields = ['apartment','billing_month','amount_due','due_date']
        labels = {
            'apartment':"Apartment",
            'billing_month':"Billing Month",
            'amount_due':"Amount due",
            'due_date':"Due date",
        }

        help_text = {
            'billing_month': "Choose date for billing month",
            'amount_due': "The money must be above 0.01"
        }

        widgets = {
            'billing_month': forms.DateInput(attrs={'type':'date'}),
            'amount_due': forms.NumberInput(attrs={'step':'0.01','min':'0.02'}),
            'due_date': forms.DateInput(attrs={'type':'date'})
        }

    def __init__(self,*args,**kwargs):
        allowed_apartments = kwargs.pop('allowed_apartments',None)
        fixed_apartments = kwargs.pop('fixed_apartments',None)
        super().__init__(*args,**kwargs)

        if allowed_apartments is not None:
            self.fields['apartment'].queryset = allowed_apartments

        if fixed_apartments is not None:
            self.fields['apartment'].initial = fixed_apartments
            self.fields['apartment'].disabled = True

    def clean_amount_due(self):
        amount_due = self.cleaned_data['amount_due']
        if amount_due is None or amount_due <= Decimal('0.01'):
            raise ValidationError('Amount must be greater than 0.01')
        return amount_due

    def clean(self):
        cleaned_data = super().clean()
        apartment = cleaned_data.get('apartment')
        billing_month = cleaned_data.get('billing_month')
        due_date = cleaned_data.get('due_date')

        if billing_month and due_date and due_date < billing_month:
            self.add_error('due_date','Due date cannot be before billing month.')

        if apartment and billing_month:
            duplicate_qs = MonthlyFee.objects.filter(
                apartment=apartment,
                billing_month=billing_month
            )
            if self.instance and self.instance.pk:
                duplicate_qs = duplicate_qs.exclude(pk=self.instance.pk)

            if duplicate_qs.exists():
                raise ValidationError(
                    'Amount due for this apartment has already been generated'
                )
        return cleaned_data

class PaymentCreateForm(forms.ModelForm):
    remaining_amount_info = forms.CharField(
        label = 'Remaining amount',
        required = False,
        disabled=True,
        help_text = 'It is calculated based on the approved payments for the fee.'
    )

    class Meta:
        model = Payment
        fields = ['monthly_fee','amount','paid_at','payment_method','reference_number']

        labels = {
            'monthly_fee': "Monthly fee",
            'amount': "Amount",
            'paid_at': "Date of payment",
            'payment_method': "Method of payment",
            'reference_number':'Reference number'
        }



        widgets = {
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.02'}),
            'paid_at': forms.DateInput(attrs={'type': 'date'}),
            'reference_number': forms.TextInput(attrs={'placeholder': 'By choice (ex. INV=2026-01)'})
        }

    def __init__(self, *args, **kwargs):
        self.fixed_fee = kwargs.pop('fixed_fee', None)
        allowed_fees= kwargs.pop('allowed_gees', None)
        super().__init__(*args, **kwargs)

        if allowed_fees is not None:
            self.fields['monthly_fee'].queryset = allowed_fees

        target_fee = self.fixed_fee or self.instance.monthly_fee_id and self.instance.monthly_fee
        if self.fixed_fee is not None:
            self.fields['monthly_fee'].initial = self.fixed_fee
            self.fields['apartment'].disabled = True

        if target_fee:
            approved_total = (
                    target_fee.payments.filter(status=Payment.StatusChoices.APPROVED).aggregate(
                        total=Sum('amount')
                    )['total'] or Decimal('0.00')
            )
            remaining = max(target_fee.amount_due - approved_total, Decimal('0.00'))
            self.fields['remaining_amount_info'].initial = f'{remaining:.2f}'
            if not self.is_bound and remaining > Decimal('0.00'):
                self.fields['amount'].initial = remaining

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is None or amount <= Decimal('0.00'):
            raise ValidationError('Amount must be greater than 0.00')
        return amount

    def clean_reference_number(self):
        ref = self.cleaned_data.get('reference_number')
        if ref is not None:
            ref = ref.strip()
            return ref or None
        return None

    def clean(self):
        cleaned_data = super().clean()
        fee = self.fixed_fee or cleaned_data.get('monthly_fee')
        billing_month = cleaned_data.get('billing_month')
        amount = cleaned_data.get('amount')

        if amount > fee.amount_due:
            self.add_error('amount','The payment cannot exceed the amount of the fee due.')

        approved_total = (
                fee.payments.filter(status=Payment.StatusChoices.APPROVED).aggregate(
                    total=Sum('amount')
                )['total'] or Decimal('0.00')
        )

        remaining = fee.amount_due - approved_total
        if amount > remaining:
            self.add_error('amount',f'Sum exceeds the remaining amount ({remaining:.2f})')
        return cleaned_data





