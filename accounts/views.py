from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.views.generic import CreateView,DetailView, UpdateView
from accounts.forms import ProfileUpdateForm,UserRegistrationForm
from accounts.models import Profile
# Create your views here.

class UserRegisterView(CreateView):
    form_class = UserRegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        resident_group = Group.objects.filter(name="Residents").first()
        if resident_group:
            self.object.groups.add(resident_group)

        if form.cleaned_data.get('request_manager_role'):
            messages.info(
                self.request,
                'Your Building Manager request has been submitted for verification.'
            )
        login(self.request, self.object)
        return response

class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

class UserLogOutView(LogoutView):
    next_page = reverse_lazy("accounts:login")


class ProfileDetailView(LoginRequiredMixin,DetailView):
    model = Profile
    template_name = "accounts/profile.html"
    context_object_name = "profile"

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.get_or_create(
            user=self.request.user,
            defaults = {"phone_number":"0000000"}
        )
        return profile

class ProfileUpdateView(LoginRequiredMixin,UpdateView):
    model = Profile
    form_class = ProfileUpdateForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.get_or_create(
            user=self.request.user,
            defaults = {"phone_number":"0000000"}
        )
        return profile

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

