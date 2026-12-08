import logging
from smtplib import SMTPException

from django.core.mail import mail_managers
from django.db import transaction

logger = logging.getLogger(__name__)


def notify_moderators(subject, message):
    """Email MODERATOR_EMAILS once the change is saved. Never fails the request."""
    def send():
        try:
            mail_managers(subject, message)
        except (SMTPException, OSError):
            logger.exception('Could not email the moderators')
    transaction.on_commit(send)
