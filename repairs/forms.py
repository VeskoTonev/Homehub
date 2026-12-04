from django import forms
from django.core.exceptions import ValidationError

from buildings.models import Building
from repairs.models import RepairRequest


class RepairRequestCreateForm(forms.ModelForm):
    class Meta:
        model = RepairRequest

        fields = ['apartment', 'title', 'description', 'category','priority','image']
        labels = {
            'apartment': "Apartment",
            'title': "Title",
            'description': "Description of the issue/s",
            'category': "Category",
            'priority': "Priority",
            'image': "Photo(Optional)",
        }

        help_texts = {
            'title': 'Between 5 and 100 symbols.',
            'description': "Describe the issue/s and where the problem is.",
        }

        widgets = {
            'title': forms.TextInput(attrs={'placeholder':'floor is broken on the first floor'}),
            'description': forms.Textarea(attrs={'rows':4,
                                                 'placeholder':'Detailed explanation of the problem.'}),
        }

    def __init__(self,*args,**kwargs):
        allowed_apartments = kwargs.pop('allowed_apartments',None)
        fixed_apartment = kwargs.pop('fixed_apartment',None)
        super().__init__(*args,**kwargs)

        if allowed_apartments is not None:
            self.fields['apartment'].queryset = allowed_apartments

        if fixed_apartment is not None:
            self.fields['apartment'].initial = fixed_apartment
            self.fields['apartment'].disabled = True

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()

        if len(title) < 5:
            raise ValidationError('The title must be at least 5 characters')
        return title

    def clean_description(self):
        description = (self.cleaned_data.get('description') or '').strip()

        if len(description) < 5:
            raise ValidationError('The description must be at least 5 characters')
        return description


class RepairRequestUpdateForm(forms.ModelForm):
    class Meta:
        model = RepairRequest

        fields = ['apartment', 'title', 'description', 'category', 'priority', 'status']
        labels = {
            'apartment': "Apartment",
            'title': "Title",
            'description': "Description of the issue/s",
            'category': "Category",
            'priority': "Priority",
            'status': "Status of repairs",
        }

        widgets = {
            'description': forms.Textarea(attrs={'rows': 4})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in ('apartment', 'title', 'description', 'category'):
            if field_name in self.fields:
                self.fields[field_name].disabled = True
                self.fields[field_name].required = False






