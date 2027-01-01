from collections import Counter

from django.core.management.base import BaseCommand
from django.utils import timezone

from reminders.models import DeadlineReminder
from reminders.delivery_services import process_reminder


class Command(BaseCommand):

    help = 'Process pending scholarship deadline reminders.'

    def add_arguments(self, parser):

        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview pending reminders without sending emails.'
        )

    def handle(self, *args, **options):

        pending = DeadlineReminder.objects.filter(
            reminder_status='Active',
            status='Pending'
        )

        if options['dry_run']:

            self.stdout.write(
                f"Pending reminders: {pending.count()}"
            )

            self.stdout.write(
                f"Currently scheduled as due: "
                f"{pending.filter(scheduled_at__lte=timezone.now()).count()}"
            )

            self.stdout.write('No emails sent.')

            return

        reminder_ids = list(
            pending.values_list('pk', 'student_id')
        )

        results = Counter()

        for reminder_id, student_id in reminder_ids:

            result = process_reminder(
                reminder_id,
                student_id
            )

            results[result] += 1

        self.stdout.write(
            self.style.SUCCESS('Reminder processing completed.')
        )

        self.stdout.write(f"Sent: {results['sent']}")
        self.stdout.write(f"Failed: {results['failed']}")
        self.stdout.write(f"Not due: {results['not_due']}")
        self.stdout.write(f"Cancelled: {results['cancelled']}")
        self.stdout.write(f"Expired: {results['expired']}")
        self.stdout.write(f"Skipped: {results['skipped']}")