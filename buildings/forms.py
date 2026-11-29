from django import forms
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError

from buildings.models import Apartment,ApartmentMembership,Building

class BuildingForm(forms.ModelForm):
    class Meta:
        model = Building
        fields = ["name", "address", "city", "postal_code", "floors_count", "manager"]
        labels = {
            "name": "Name of the building",
            "address": "Address",
            "city": "City",
            "postal_code": "Postal code",
            "floors_count": "Count of floors",
            "manager": "Manager",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "ЖС Изгрев"}),
            "address": forms.TextInput(attrs={"placeholder": "бул. Ян Хуняди 3"}),
            "city": forms.TextInput(attrs={"placeholder": "Варна"}),
            "postal_code": forms.TextInput(attrs={"placeholder": "ЖС 4000"}),
        }

    def __init__(self,*args,**kwargs):
        user = kwargs.pop('user',None)
        super().__init__(*args,**kwargs)

        if user and not user.is_superuser:
            self.fields['manager'].disabled = True

class ApartmentForm(forms.ModelForm):
    class Meta:
        model = Apartment
        fields = ["building", "apartment_number", "floors", "area", "rooms_count"]
        labels = {
            "building": "Building name",
            "apartment_number": "Apartment number",
            "area": "Area(кв. м.)",
            "rooms_count": "Amount of rooms",
        }
        widgets = {
            "apartment_number": forms.TextInput(attrs={"placeholder": "12/ ап. 23"}),
        }

    def __init__(self, *args, **kwargs):
        fixed_building = kwargs.pop("fixed_building",None)
        super().__init__(*args, **kwargs)
        if fixed_building is not None:
            self.fields["building"].initial = fixed_building
            self.fields["building"].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        building = cleaned_data.get("building")
        floors = cleaned_data.get('floors')
        if building and floors is not None and floors > building.floors_count:
            self.add_error("floors","The apartment cannot exceed the number of floors.")
        return cleaned_data

class ApartmentMembershipForm(forms.ModelForm):
    class Meta:
        model = ApartmentMembership
        fields = ["user", "apartment", "membership_role", "start_date", "end_date","is_active"]
        labels = {
            "building": "User",
            "apartment": "Apartment",
            "membership_role": "Role",
            "start_date": "Start date",
            "end_date": "End date",
            "is_active": "Active membership",
        }
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        fixed_apartment = kwargs.pop("fixed_apartment",None)
        super().__init__(*args, **kwargs)
        if fixed_apartment is not None:
            self.fields["apartment"].initial = fixed_apartment
            self.fields["apartment"].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        if start_date and end_date is not None and end_date < start_date:
            raise ValidationError({"end_date":"End date must be greater than start date."})
        return cleaned_data

