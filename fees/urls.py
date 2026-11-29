from django.urls import path

from fees.views import *

app_name = 'fees'

urlpatterns = [
    path('', MonthlyFeeListView.as_view(), name='fee_list'),
    path('create/',MonthlyFeeCreateView.as_view(), name='fee_create'),
    path('apartments/<int:apartment_pk>/create/'
         ,MonthlyFeeCreateView.as_view(),
         name='apartment_fee_create'),
    path('<int:pk>/', MonthlyFeeDetailView.as_view(), name='fee_detail'),
    path('<int:pk>/edit/', MonthlyFeeUpdateView.as_view(), name='fee_edit'),
    path('<int:pk>/delete/', MonthlyFeeDeleteView.as_view(), name='fee_delete'),
    path('payment/create/', PaymentCreateView.as_view(), name='payment_create'),
    path('<int:fee_pk>/payments/create/', PaymentCreateView.as_view(), name='fee_payment_create'),
    
]