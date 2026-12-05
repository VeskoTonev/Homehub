from decimal import Decimal
from celery import shared_task
from django.db.models import OuterRef, Subquery,Sum, Value, DecimalField
from django.db.models.functions import Coalesce
from django.utils import timezone

from fees.models import MonthlyFee, Payment

@shared_task
def check_unpaid_fees_summary():
    approved_payments_subquery = (
        Payment.objects.filter(
            monthly_fee=OuterRef('pk'),
            status = Payment.StatusChoices.APPROVED
        )
    ).values('monthly_fee').annotate(total_paid = Sum('amount')).values('total_paid')

    fees = MonthlyFee.objects.select_related('apartment','apartment__building').annotate(
        paid_amount =Coalesce(
            Subquery(
                approved_payments_subquery,
                output_field=DecimalField(max_digits=10, decimal_places=2),
            ),
            Value(Decimal('0.00')),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    )

    unpaid_count = 0
    total_remaining = Decimal('0.00')

    for fee in fees:
        remaining = max(fee.amount_due - fee.paid_amount, Decimal('0.00'))
        if remaining > Decimal('0.00'):
            unpaid_count +=1
            total_remaining += remaining

    return {
        'checked_at':timezone.now().isoformat(),
        'unpaid_fees_count':unpaid_count,
        'total_remaining': f'{total_remaining:.2f}'
    }