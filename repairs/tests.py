from django.test import override_settings
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from datetime import date

from buildings.models import ApartmentMembership, Apartment, Building
from repairs.models import RepairRequest

# Create your tests here.
User = get_user_model()

@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True
)

class RepairTests(APITestCase):
    def setUp(self):
        self.client = APIClient(HTTP_HOST='127.0.0.1')
        self.managers_group, _ = Group.objects.get_or_create(
            name='Building Managers'
        )
        self.residents_group, _ = Group.objects.get_or_create(
            name='Residents'
        )

        self.manager = User.objects.create_user(
            username='r_mgr', email='a_mgr@wxample.com',password='StrongPassword123!'
        )
        self.manager.groups.add(self.managers_group)
        self.resident = User.objects.create_user(
            username='r_res', email='a_res@wxample.com',password='StrongPassword123!'
        )
        self.resident.groups.add(self.residents_group)

        self.outsider = User.objects.create_user(
            username='r_out', email='a_out@wxample.com',password='StrongPassword123!'
        )
        self.resident.groups.add(self.residents_group)


        self.building = Building.objects.create(
            name='Green Park',
            city='Varna',
            address='9 Parkova St',
            floors_count=4,
            manager=self.manager,
        )
        self.apartment = Apartment.objects.create(
            building=self.building,
            apartment_number='5',
            floors=1,
            rooms_count=2,
            area=Decimal('50.00'),
        )
        ApartmentMembership.objects.create(
            user=self.resident,
            apartment=self.apartment,
            start_date=date(2026, 1, 1),
            is_active=True,
        )

    def test_01_outsider_cannot_create_repair_for_other_apartment(self):
        self.client.force_authenticate(user=self.outsider)
        response = self.client.post(
            '/api/repairs/',
            {
                'apartment':self.apartment.id,
                'title': 'Water leak',
                'description': 'Leak in the corridor',
                'category': RepairRequest.CategoryChoices.PLUMBING,
                'priority': RepairRequest.PriorityChoices.HIGH,
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_02_residents_creates_repair_and_triggers_on_commit(self):
        self.client.force_authenticate(user=self.resident)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(
                '/api/repairs/',
                {
                    'apartment': self.apartment.id,
                    'title': 'Broken lock',
                    'description': 'Entrance door lock is stuck',
                    'category': RepairRequest.CategoryChoices.OTHER,
                    'priority':  RepairRequest.PriorityChoices.MEDIUM,
                    'status': RepairRequest.StatusChoices.PENDING
                },
                format='json'
            )
            if response.status_code != status.HTTP_201_CREATED:
                print('REPAIR 400:', response.data)
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertEqual(RepairRequest.objects.count(),1)

    def test_03_manager_sees_repairs_in_managed_buildings(self):
        RepairRequest.objects.create(
            apartment=self.apartment,
            submitted_by=self.resident,
            title='Lightning issue',
            description='Hallway lights is not working',
            category=RepairRequest.CategoryChoices.ELECTRICAL,
            priority=RepairRequest.PriorityChoices.LOW,
            status=RepairRequest.StatusChoices.PENDING,
        )
        self.client.force_authenticate(user=self.manager)
        response = self.client.get('/api/repairs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)







