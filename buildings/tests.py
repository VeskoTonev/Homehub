from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from datetime import date

from buildings.models import ApartmentMembership, Apartment, Building
# Create your tests here.

User = get_user_model()

class BuildingTests(APITestCase):
    def setUp(self):
        self.client = APIClient(HTTP_HOST='127.0.0.1')
        self.managers_group, _ = Group.objects.get_or_create(
            name = 'Building Managers'
        )
        self.residents_group, _ = Group.objects.get_or_create(
            name ='Residents'
        )

        self.manager = User.objects.create_user(
            username='b_mgr', email='a_mgr@wxample.com',password = 'StrongPassword123!'
        )
        self.manager.groups.add(self.managers_group)
        self.resident = User.objects.create_user(
            username='b_res', email='a_res@wxample.com',password='StrongPassword123!'
        )
        self.resident.groups.add(self.residents_group)

        self.building = Building.objects.create(
            name='Sea Star Residents',
            city='Varna',
            address='12 Primorski Blvd',
            floors_count=6,
            manager=self.manager,
        )
        self.apartment = Apartment.objects.create(
            building=self.building,
            apartment_number ='1',
            floors=1,
            rooms_count=3,
            area=Decimal('72.50'),
        )
        self.membership = ApartmentMembership.objects.create(
            user=self.resident,
            apartment=self.apartment,
            start_date=date(2026,1,1),
            is_active=True,
        )

    def test_01_resident_cannot_create_building(self):
        self.client.force_authenticate(user=self.resident)
        response = self.client.post(
            '/api/buildings/',
            {
                'name':'Unauthorized Building',
                'city':'Varna',
                'address':'1 Test St',
                'floors_count':5,
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_02_manager_creates_building_and_becomes_manager(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            '/api/buildings/',
            {
                'name': 'New Block',
                'city': 'Varna',
                'address': '15 New St',
                'floors_count': 8,
            },
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Building.objects.get(pk=response.data['id'])
        self.assertEqual(created.manager, self.manager)

    def test_03_resident_sees_only_active_membership_apartments(self):
        self.client.force_authenticate(user=self.resident)
        response = self.client.get('/api/apartments/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item['apartment_number'] for item in response.data], ['1'])

    def test_04_inactive_membership_hides_apartment(self):
        self.membership.is_active = False
        self.membership.save()
        self.client.force_authenticate(user=self.resident)
        response = self.client.get('/api/apartments/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data),0)






