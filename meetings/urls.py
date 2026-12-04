from django.urls import path

from meetings.views import *

app_name = 'meetings'

urlpatterns = [
    path('', MeetingListView.as_view(), name='meeting_list'),
    path('create/', MeetingCreateView.as_view(), name='meeting_create'),
    path('<int:pk>/', MeetingDetailView.as_view(), name='meeting_detail'),
    path('<int:pk>/edit/', MeetingUpdateView.as_view(), name='meeting_edit'),
    path('<int:pk>/delete/', MeetingDeleteView.as_view(), name='meeting_delete'),
    path('<int:pk>/results/', MeetingResultsView.as_view(), name='meeting_results'),
    path('<int:meeting_pk>/agenda/add/', AgendaItemCreateView.as_view(), name='agenda_item_add'),
    path('agenda/<int:pk>/delete/', AgendaItemDeleteView.as_view(), name='agenda_item_delete'),
    path('<int:meeting_pk>/participants/add/', MeetingParticipantCreateView.as_view(), name='participant_add'),
    path('agenda/<int:agenda_item_pk>/vote/', VoteCreateView.as_view(), name='vote_create'),
]