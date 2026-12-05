from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from django.utils import timezone
from datetime import date

from buildings.models import ApartmentMembership, Apartment, Building
from fees.models import MonthlyFee, Payment
from fees.tasks import check_unpaid_fees_summary
# Create your tests here.

User = get_user_model()

@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True
)
class FeesTests(APITestCase):
    def setUp(self):
        self.client = APIClient(HTTP_HOST='127.0.0.1')
        self.managers_group, _ = Group.objects.get_or_create(
            name = 'Building Managers'
        )
        self.residents_group, _ = Group.objects.get_or_create(
            name ='Residents'
        )

        self.manager = User.objects.create_user(
            username='f_mgr', email='a_mgr@wxample.com',password = 'StrongPassword123!'
        )
        self.manager.groups.add(self.managers_group)
        self.resident = User.objects.create_user(
            username='f_res', email='a_res@wxample.com',password='StrongPassword123!'
        )
        self.resident.groups.add(self.residents_group)

        self.building = Building.objects.create(
            name='Coastal View',
            city='Varna',
            address='4 Morska St',
            floors_count=5,
            manager=self.manager,
        )
        self.apartment = Apartment.objects.create(
            building=self.building,
            apartment_number ='3',
            floors=1,
            rooms_count=2,
            area=Decimal('60.00'),
        )
        ApartmentMembership.objects.create(
            user=self.resident,
            apartment=self.apartment,
            start_date=date(2026, 1, 1),
            is_active=True,
        )

    def test_01_manager_can_create_monthly_fee(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            '/api/fees/',
            {
                'apartment': self.apartment.id,
                'billing_month': '2026-12-01',
                'amount_due': '50.00',
                'due_date': '2026-12-20',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(MonthlyFee.objects.count(), 1)

    def test_02_negative_fee_amount_is_rejected(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            '/api/fees/',
            {
                'apartment': self.apartment.id,
                'billing_month': '2026-12-01',
                'amount_due': '-10.00',
                'due_date': '2026-12-20',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_03_resident_records_payment_and_sets_recorded_by(self):
        fee = MonthlyFee.objects.create(
            apartment=self.apartment,
            billing_month=date(2026,12,1),
            amount_due=Decimal('40.00'),
            due_date=date(2026, 12, 20)
        )
        self.client.force_authenticate(user=self.resident)
        response = self.client.post(
            '/api/payments/',
            {
                'monthly_fee': fee.id,
                'amount': '40.00',
                'paid_at': '2026-12-05',
                'payment_method': Payment.PaymentMethodChoices.CASH,
                'reference_number': 'PAY-101'
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        payment = Payment.objects.get(pk=response.data['id'])
        self.assertEqual(payment.recorded_by, self.resident)

    def test_04_check_unpaid_fees_summary_task_runs(self):

         MonthlyFee.objects.create(
            apartment=self.apartment,
            billing_month=date(2026,11,1),
            amount_due=Decimal('35.00'),
            due_date=date(2026, 11, 15)
        )

         summary = check_unpaid_fees_summary.apply().get()
         self.assertIn('unpaid_fees_count',summary)
         self.assertIn('total_remaining',summary)




