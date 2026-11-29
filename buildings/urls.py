from django.urls import path

from buildings.views import *

app_name = 'buildings'

urlpatterns = [
    # Buildings
    path('',BuildingListView.as_view(),name='building_list'),
    path('create/',BuildingCreateView.as_view(),name='building_create'),
    path('<int:pk>/',BuildingDetailView.as_view(),name='building_detail'),
    path('<int:pk>/edit/',BuildingUpdateView.as_view(),name='building_edit'),
    path('<int:pk>/delete/',BuildingDeleteView.as_view(),name='building_delete'),

    # Apartments
    path('apartments/', ApartmentListView.as_view(), name='apartment_list'),
    path('apartments/create/', ApartmentCreateView.as_view(), name='apartment_create'),
    path(
        '<int:building_pk>/apartments/create/',
        ApartmentCreateView.as_view(),
        name='building_apartment_create'
    ),
    path('apartments/<int:pk>/', ApartmentDetailView.as_view(), name='apartment_detail'),
    path('apartment/<int:pk>/edit/', ApartmentUpdateView.as_view(), name='apartment_edit'),
    path('apartment/<int:pk>/delete/', ApartmentDeleteView.as_view(), name='apartment_delete'),

    # Residents memberships
    path('memberships/', ApartmentMembershipListView.as_view(), name='membership_list'),
    path('membership/create/', ApartmentMembershipCreateView.as_view(), name='membership_create'),
    path(
        'apartment/<int:apartment_pk>/memberships/create/',
         ApartmentMembershipCreateView.as_view(),
         name='apartment_membership_create'
    ),
    path('membership/<int:pk>/edit/', ApartmentMembershipUpdateView.as_view(), name='membership_edit'),
    path('membership/<int:pk>/delete/', ApartmentMembershipDeleteView.as_view(), name='membership_delete'),


]