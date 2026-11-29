from django.urls import path

from accounts.views import *

app_name = "accounts"

urlpatterns = [
    path("register/", UserRegisterView.as_view(), name='register'),
    path("login/", UserLoginView.as_view(), name='login'),
    path("logout/", UserLogOutView.as_view(), name='logout'),
    path("profile/", ProfileDetailView.as_view(), name='profile'),
    path("profile/edit/", ProfileUpdateView.as_view(), name='profile_edit'),

]