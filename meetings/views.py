from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView,DeleteView,DetailView,ListView,UpdateView

from accounts.mixins import BuildingManagerRequiredMixin
from accounts.models import User
from buildings.models import ApartmentMembership, Building
from meetings.forms import AgendaItemForm,MeetingForm,MeetingParticipantForm, VoteForm
from meetings.models import AgendaItem,Meeting,MeetingParticipants,Vote

# Create your views here.

def user_can_view_meeting(user,meeting):
    if not user.is_authenticated or not meeting:
        return False
    if user.is_superuser:
        return True
    if meeting.building.manager_id == user.id:
        return True
    if MeetingParticipants.objects.filter(meeting=meeting,user=user).exists():
        return True
    return ApartmentMembership.objects.filter(
        user = user,
        apartment__building = meeting.building,
        is_active = True
    ).exists()


def user_can_manage_meeting(user,meeting):
    if not user.is_authenticated or not meeting:
        return False
    if user.is_superuser:
        return True
    return(
        user.groups.filter(name='Building Managers').exists()
        and meeting.building.manager_id == user.id
    )


class MeetingViewAccessMixin(LoginRequiredMixin, UserPassesTestMixin):

    def test_func(self):
        return user_can_view_meeting(self.request.user, self.get_object())


class MeetingManageAccessMixin(BuildingManagerRequiredMixin, UserPassesTestMixin):

    def test_func(self):
        return user_can_manage_meeting(self.request.user, self.get_object())


class MeetingListView(LoginRequiredMixin, ListView):

    model = Meeting
    template_name = 'meetings/meeeting_list.html'
    context_object_name = 'meetings'

    def get_queryset(self):
        user = self.request.user
        qs = Meeting.objects.select_related(
            'building',
        ).annotate(
            agenda_count=Count('agenda_items',distinct=True),
            participants_count=Count('participants', distinct=True)
        )

        if not user.is_superuser:
            if user.groups.filter(name='Building Managers').exists():
                qs = qs.filter(building__manager=user)
            else:
                number_buildings_ids = ApartmentMembership.objects.filter(
                    user = user,
                    is_active=True,
                ).values_list('apartment__building_id',flat=True)
                participants_meeting_ids = MeetingParticipants.objects.filter(
                    user=user,
                ).values_list('meeting_id', flat=True)
                qs = qs.filter(
                    Q(building_id__in=number_buildings_ids) | Q(id__in=participants_meeting_ids)
                ).distinct()

        status = self.request.GET.get('status')
        if status in Meeting.StatusChoices.values:
            qs = qs.filter(status=status)
        return qs.order_by('-scheduled_at','-id')


class MeetingDetailView(MeetingViewAccessMixin, DetailView):
    model = Meeting
    template_name = 'meetings/meeting_detail.html'
    context_object_name = 'meeting'

    def get_queryset(self):
        return (
            super().get_queryset().select_related(
                'building',).prefetch_related(
                'agenda_items__votes', 'participants__user'
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        meeting = self.object

        agenda_items = list(meeting.agenda_items.all())

        user_votes_by_item = {
            v.agenda_item_id : v
            for v in Vote.objects.filter(agenda_item__in=agenda_items, user = user)
        }

        is_participant = MeetingParticipants.objects.filter(meeting=meeting, user=user).exists()

        enriched_items = []
        for item in agenda_items:
            votes = list(item.votes.all())
            yes_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.YES)
            no_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.NO)
            abstain_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.ABSTAIN)
            existing_vote = user_votes_by_item.get(item.id)

            enriched_items.append(
                {
                    'item' : item,
                    'yes_count' : yes_count,
                    'no_count' : no_count,
                    'abstain_count' : abstain_count,
                    'total_votes' : len(votes),
                    'user_vote' : existing_vote,
                    'can_vote': (
                        item.voting_enabled
                        and is_participant
                        and existing_vote is None
                        and meeting.status == Meeting.StatusChoices.SCHEDULED
                    ),

                }
            )

        context['agenda_items_data'] = enriched_items
        context['participants'] = meeting.participants.select_related('user').order_by('user__username')
        context['can_manage'] = user_can_manage_meeting(user, meeting)
        context['is_participant'] = is_participant

        return context

class MeetingCreateView(BuildingManagerRequiredMixin, CreateView):
    model = Meeting
    form_class = MeetingForm
    template_name = 'meetings/meeting_form.html'

    def get_allowed_buildings(self):
        qs = Building.objects.all()
        if not self.request.user.is_superuser:
            qs = qs.filter(manager=self.request.user)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['allowed_buildings'] = self.get_allowed_buildings()
        return kwargs

    def get_success_url(self):
        return reverse('meetings:meeting_detail',kwargs={'pk':self.object.pk})

class MeetingUpdateView(MeetingManageAccessMixin, UpdateView):

    model = Meeting
    form_class = MeetingForm
    template_name = 'meetings/meeting_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        qs = Building.objects.all()
        if not self.request.user.is_superuser:
            qs=qs.filter(manager=self.request.user)
        kwargs['allowed_buildings'] = qs
        return kwargs

    def get_success_url(self):
        return reverse('meetings:meeting_detail', kwargs={'pk': self.object.pk})


class MeetingDeleteView(MeetingManageAccessMixin, DeleteView):
    model = Meeting
    template_name = 'meetings/meeting_confirm_delete.html'
    success_url = reverse_lazy('meetings:meeting_list')

    def get_queryset(self):
        qs = super().get_queryset().select_related('building')
        if not self.request.user.is_superuser:
            qs = qs.filter(building__manager=self.request.user)
        return qs


class AgendaItemCreateView(BuildingManagerRequiredMixin, CreateView):
    model = AgendaItem
    form_class = AgendaItemForm
    template_name = 'meetings/agenda_item_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.meeting = get_object_or_404(
            Meeting.objects.select_related('building'),
            pk=kwargs['meeting_pk']
        )
        if not user_can_manage_meeting(request.user, self.meeting):
            return self.handle_no_permission()
        return super().dispatch(request, *args,**kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['fixed_meeting'] = self.meeting
        return kwargs

    def form_valid(self, form):
        form.instance.meeting = self.meeting
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('meetings:meeting_detail', kwargs={'pk':self.meeting.pk})


class AgendaItemDeleteView(BuildingManagerRequiredMixin, DeleteView):
    model = AgendaItem
    template_name = 'meetings/agenda_item_confirm_delete.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('meeting__building')
        if not self.request.user.is_superuser:
            qs = qs.filter(meeting__building__manager=self.request.user)
        return qs

    def get_success_url(self):
        return reverse('meetings:meeting_detail',kwargs={'pk':self.object.meeting.pk})


class MeetingParticipantCreateView(BuildingManagerRequiredMixin, CreateView):

    model = MeetingParticipants
    form_class = MeetingParticipantForm
    template_name = 'meetings/participant_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.meeting = get_object_or_404(
            Meeting.objects.select_related('building'),
            pk=kwargs['meeting_pk']
        )
        if not user_can_manage_meeting(request.user, self.meeting):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['fixed_meeting'] = self.meeting

        if self.request.user.is_superuser:
            kwargs['allowed_users'] = User.objects.all()
        else:
            member_user_ids = ApartmentMembership.objects.filter(
                apartment__building=self.meeting.building,
                is_active=True
            ).values_list('user_id',flat=True)
            kwargs['allowed_users'] = User.objects.filter(id__in=member_user_ids).distinct()
        return kwargs

    def form_valid(self, form):
        form.instance.meeting = self.meeting
        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, 'This user is already in the meeting.')
            return self.form_invalid(form)

    def get_success_url(self):
        return reverse('meetings:meeting_detail',kwargs={'pk':self.meeting.pk})


class VoteCreateView(LoginRequiredMixin, CreateView):
    model = Vote
    form_class = VoteForm
    template_name = 'meetings/vote_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.agenda_item = get_object_or_404(
            AgendaItem.objects.select_related('meeting','meeting__building'),
            pk=kwargs['agenda_item_pk']
        )
        if not user_can_view_meeting(request.user, self.agenda_item.meeting):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['agenda_item'] = self.agenda_item
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['agenda_item'] = self.agenda_item
        context['meeting'] = self.agenda_item.meeting
        return context

    def form_valid(self,form):
        form.instance.agenda_item = self.agenda_item
        form.instance.user = self.request.user

        if Vote.objects.filter(agenda_item=self.agenda_item,user=self.request.user).exists():
            form.add_error(None, 'You have already voted for this point.')
            return self.form_invalid(form)

        try:
            with transaction.atomic():
                return super().form_valid(form)
        except IntegrityError:
            form.add_error(None, 'You have already voted for this point.')
            return self.form_invalid(form)

    def get_success_url(self):
        return reverse('meetings:meeting_detail',kwargs={'pk':self.agenda_item.meeting.pk})


class MeetingResultsView(MeetingViewAccessMixin, DetailView):
    model = Meeting
    template_name = 'meetings/meeting_results.html'
    context_object_name = 'meeting'

    def get_queryset(self):
        return (
            super().get_queryset().select_related(
                'building').prefetch_related(
                'agenda_items__votes'
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        results = []
        for item in self.object.agenda_items.all():
            votes = list(item.votes.all())
            yes_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.YES)
            no_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.NO)
            abstain_count = sum(1 for v in votes if v.choice == Vote.VoteChoices.ABSTAIN)

            results.append(
                {
                    'item': item,
                    'yes_count': yes_count,
                    'no_count': no_count,
                    'abstain_count': abstain_count,
                    'total_votes': len(votes),
                }
            )
        context['results'] = results

        return context




