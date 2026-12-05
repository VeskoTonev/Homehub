import logging
from celery import shared_task
from repairs.models import RepairRequest

logger = logging.getLogger(__name__)

@shared_task(autoretry_for=(Exception,), retry_backoff=5,rettry_kwargs={'max_retries':3})
def notify_repair_request_created(repair_id:int):

    repair = (
        RepairRequest.objects.select_related('apartment','apartment__building','submitted_by')
        .filter(pk=repair_id)
        .first()
    )
    if not repair:
        logger.warning('RepairRequest with id=%s not found for async notification.',repair_id)
        return {'status':'missing','repair_id':repair_id}

    logger.info(
        "Async notification: New repair #%s ('%s') in building '%s', apt '%s', prority=%s.",
        repair.pk,
        repair.title,
        repair.apartment.building,
        repair.apartment,
        repair.priority,
    )
    return {'status': 'notified', 'repair_id': repair.pk}