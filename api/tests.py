from django.test import override_settings
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from datetime import date

from buildings.models import ApartmentMembership, Apartment, Building

User = get_user_model()

@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True
)
class APIIntegrationTests(APITestCase):
    def setUp(self):
        self.client = APIClient(HTTP_HOST='127.0.0.1')
        self.managers_group, _ = Group.objects.get_or_create(
            name='Building Managers',
        )
        self.residents_group, _ = Group.objects.get_or_create(
            name='Residents'
        )

        self.manager = User.objects.create_user(
            username='a_mgr',email='a_mgr@wxample.com',password='StrongPassword123!'
        )
        self.manager.groups.add(self.managers_group)

        self.other_manager = User.objects.create_user(
            username='a_mgr2', email='a_mgr2@wxample.com',
            password='StrongPassword123!'
        )
        self.other_manager.groups.add(self.managers_group)

        self.resident = User.objects.create_user(
            username='a_res',email='a_res@wxample.com'
,password='StrongPassword123!'
        )
        self.resident.groups.add(self.residents_group)

        self.building = Building.objects.create(
            name='Building A',
            city='Varna',
            address='1 First St',
            floors_count=5,
            manager=self.manager,
        )

        self.other_building = Building.objects.create(
            name='Building B',
            city='Varna',
            address='2 Second St',
            floors_count=4,
            manager=self.other_manager,
        )

        self.apartment = Apartment.objects.create(
            building=self.building,
            apartment_number='1',
            floors=1,
            rooms_count=3,
            area=Decimal('70.00'),
        )
        ApartmentMembership.objects.create(
            user=self.resident,
            apartment=self.apartment,
            start_date=date(2026, 1, 1),
            is_active=True,
        )

    def test_01_anonymous_user_denied_on_api(self):
        response = self.client.get('/api/buildings/')
        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_02_manager_queryset_filters_own_buildings(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.get('/api/buildings/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [item['name'] for item in response.data]
        self.assertIn('Building A', names)
        self.assertNotIn('Building B', names)

    def test_03_manager_cannot_add_apartment_to_foreign_building(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            '/api/apartments/',
            {
                'building': self.other_building.id,
                'apartment_number': '8',
                'floors':2,
                'rooms_count':2,
                'area':'50.00',
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_04_duplicate_active_membership_rejected(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            '/api/memberships/',
            {
                'user': self.resident.id,
                'apartment': self.apartment.id,
                'start_date':'2026-02-10',
                'is_active': True,
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_05_check_unpaid_returns_queued(self):
        self.client.force_authenticate(user=self.manager)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post('/api/fees/check_unpaid/', format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(response.data.get('status'), 'queued')








