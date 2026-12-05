import logging
from celery import shared_task
from meetings.models import Meeting, Vote

logger = logging.getLogger(__name__)

@shared_task
def summarize_meeting_votes(meeting_id:int):
    meeting = Meeting.objects.prefetch_related('agenda_items__votes').filter(
        pk=meeting_id
    ).first()

    if not meeting:
        logger.warning('Meeting with id=%s not found for vote summary.', meeting_id)
        return {'status': 'missing', 'meeting_id': meeting_id}

    item_summary = []
    for item in meeting.agenda_items.all():
        votes = list(item.votes.all())
        item_summary.append({
            'agenda_item_id':item.pk,
            'title':item.title,
            'yes': sum(1 for v in votes if v.choice == Vote.VoteChoices.YES),
            'no':sum(1 for v in votes if v.choice == Vote.VoteChoices.NO),
            'abstain':sum(1 for v in votes if v.choice == Vote.VoteChoices.ABSTAIN),
            'total':len(votes),
        })

    logger.info('Summarized votes for meeting #%s (%s).', meeting.pk, meeting.title)
    return {
        'status':'ok',
        'meeting_id':meeting.pk,
        'agenda_items':item_summary
    }