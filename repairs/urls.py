from django.urls import path

from repairs.views import *

app_name = 'repairs'

urlpatterns = [
    path('',RepairRequestListView.as_view(),name='repair_list'),
    path('create/',RepairRequestCreateView.as_view(),name='repair_create'),
    path('apartments/<int:apartment_pk>/create/',
         RepairRequestCreateView.as_view(),
         name='apartment_repair_create'),
    path('<int:pk>/', RepairRequestDetailView.as_view(), name='repair_detail'),
    path('<int:pk>/edit/', RepairRequestUpdateView.as_view(), name='repair_edit'),
    path('<int:pk>/delete/', RepairRequestDeleteView.as_view(), name='repair_delete'),

]