from django.core.management.base import BaseCommand

from apps.logistics.demo import reset_picking_demo


class Command(BaseCommand):
    help = "Yig'ish navbati uchun muddatsiz demo buyurtmalarni (DEMO-PICK-*) qayta yaratadi."

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS(f'Yig\'ish demo: {reset_picking_demo()}'))
