from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from buildings.models import Building
from meetings.models import AgendaItem, Meeting, MeetingParticipants, Vote

class MeetingForm(forms.ModelForm):

    class Meta:
        model = Meeting

        fields = ['building', 'title', 'description', 'scheduled_at', 'location', 'status']
        labels = {
            'building': "Building",
            'title': "Title",
            'description': "Description",
            'scheduled_at': "Date and time of meeting",
            'location': "Location",
            'status': "Meeting status",
        }

        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Yearly budget meeting'}),
            'description': forms.Textarea(attrs={'rows': 4,
                                                 'placeholder': 'More information.'}),
            'scheduled_at':forms.DateTimeInput(attrs={'type':'datetime-local'},
                                           format='%Y-%m-%dT%H:%M'),
            'location':forms.TextInput(attrs={'placeholder':'lobby or online'})
        }

    def __init__(self, *args, **kwargs):
        allowed_buildings = kwargs.pop('allowed_buildings',None)
        fixed_building = kwargs.pop('fixed_buildings',None)

        super().__init__(*args, **kwargs)

        if 'scheduled_at' in self.fields:
            self.fields['scheduled_at'].input_formats = [
                '%Y-%m-%dT%H:%M',
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M'
            ]

        if allowed_buildings is not None:
            self.fields['building'].queryset = allowed_buildings

        if fixed_building is not None:
            self.fields['building'].initial = fixed_building
            self.fields['building'].disabled = True

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()

        if len(title) < 3:
            raise ValidationError('The title must be at least 3 characters')
        return title

    def clean_location(self):
        location = (self.cleaned_data.get('location') or '').strip()

        if len(location) < 3:
             raise ValidationError('The location must be at least 3 characters')
        return location

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        scheduled_at = cleaned_data.get('scheduled_at')

        if(
            status == Meeting.StatusChoices.SCHEDULED
            and scheduled_at
            and scheduled_at < timezone.now()
        ):
             self.add_error('scheduled_at','Meeting cannot be in the past')
        return cleaned_data


class AgendaItemForm(forms.ModelForm):
    class Meta:
        model = AgendaItem
        fields = ['meeting', 'order', 'title', 'description', 'voting_enabled',]
        labels = {
            'meeting': "Meeting",
            'order': "Order",
            'title': "Title",
            'description': "Description",
            'location': "Location",
            'voting_enabled': "Voting enabled",
        }

        widgets = {
            'order': forms.NumberInput(attrs={'min': 1, 'max': 100}),
            'title': forms.TextInput(attrs={'placeholder': 'Choosing a cleaning company'}),
            'description': forms.Textarea(attrs={'rows': 3,}),
        }

    def __init__(self, *args, **kwargs):
        allowed_meetings = kwargs.pop('allowed_meetings', None)
        self.fixed_meeting = kwargs.pop('fixed_meeting', None)

        super().__init__(*args, **kwargs)


        if allowed_meetings is not None:
            self.fields['meeting'].queryset =allowed_meetings

        if self.fixed_meeting is not None:
            self.fields['meeting'].initial = self.fixed_meeting
            self.fields['meeting'].disabled = True

    def clean_order(self):
        order = self.cleaned_data.get('order')

        if order is None or order < 1 or order > 100:
            raise ValidationError('The order must be between 1 and 100')
        return order

    def clean(self):
        cleaned_data = super().clean()
        meeting = self.fixed_meeting or cleaned_data.get('meeting')
        order = cleaned_data.get('order')

        if meeting and order is not None:
            qs = AgendaItem.objects.filter(meeting=meeting, order=order)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('order', 'There is already a point with this number in the Order')

        return cleaned_data


class MeetingParticipantForm(forms.ModelForm):

    class Meta:
        model = MeetingParticipants
        fields = ['meeting', 'user', 'attendance_status']
        labels = {
            'meeting': "Meeting",
            'user': "User / Participant",
            'attendance_status': "Attendance status",
        }

    def __init__(self, *args, **kwargs):
        allowed_users = kwargs.pop('allowed_users', None)
        self.fixed_meeting = kwargs.pop('fixed_meetings', None)

        super().__init__(*args, **kwargs)


        if allowed_users is not None:
            self.fields['user'].queryset =allowed_users

        if self.fixed_meeting is not None:
            self.fields['meeting'].inital = self.fixed_meeting
        self.fields['meeting'].disabled = True


    def clean(self):
        cleaned_data = super().clean()
        meeting = self.fixed_meeting or cleaned_data.get('meeting')
        user = cleaned_data.get('user')

        if meeting and user:
            qs = MeetingParticipants.objects.filter(meeting=meeting, user=user)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error('user','This user is already added as a participant')

        return cleaned_data

class VoteForm(forms.ModelForm):

    class Meta:

        model = Vote
        fields = ['choice']
        widgets = {
            'choice': forms.RadioSelect
        }

    def __init__(self, *args, **kwargs):
        self.agenda_item = kwargs.pop('agenda_item')
        self.user = kwargs.pop('user')

        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()

        if not self.agenda_item.voting_enabled:
            raise ValidationError('Voting for this point of the order is disabled.')

        is_participant = MeetingParticipants.objects.filter(
            meeting = self.agenda_item.meeting,
            user = self.user,
        ).exists()
        if not is_participant:
            raise ValidationError('Only registered participants can vote.')

        already_voted = Vote.objects.filter(
            agenda_item=self.agenda_item,
            user=self.user,
        ).exists()
        if already_voted:
            raise ValidationError('You have already voted about this point.')

        return cleaned_data




