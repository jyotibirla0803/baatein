import logging, time
from django.core.management.base import BaseCommand
from core.services import expire
from bookings.logic import remind_all, settle_all

class Command(BaseCommand):
    help = "End unanswered and out-of-balance sessions. Use --loop to keep running."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true")

    def handle(self, *args, loop=False, **options):
        while True:
            try:
                expire()
                settle_all()
                remind_all()
            except Exception:
                if not loop:
                    raise
                logging.getLogger(__name__).exception("expire failed")
            if not loop:
                return
            time.sleep(3)
