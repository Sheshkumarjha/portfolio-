import logging
from django.conf import settings
from django.core.mail import EmailMessage

from .models import Enquiry

logger = logging.getLogger(__name__)


def notify_owner(entry):
    """Save first. A mail server error must not discard a visitor's enquiry."""
    if not settings.NOTIFICATIONS_ENABLED:
        return False
    try:
        delivered = EmailMessage(
            subject=f"Portfolio enquiry #{entry.pk}",
            body=f"From {entry.name} <{entry.email}>\n\n{entry.message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_TO], reply_to=[entry.email],
        ).send()
    except Exception as exc:
        logger.warning("Notification %s failed (%s)", entry.pk, type(exc).__name__)
        delivered = False
    entry.notification = Enquiry.Status.SENT if delivered else Enquiry.Status.FAILED
    entry.save(update_fields=["notification"])
    return bool(delivered)
