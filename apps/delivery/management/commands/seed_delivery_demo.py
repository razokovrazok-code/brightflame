from django.core.management.base import BaseCommand

from apps.delivery.demo import reset_demo_data


class Command(BaseCommand):
    help = "Yuklar/haydovchilar/transport uchun demo ma'lumotlarni qayta yaratadi (faqat is_demo yozuvlar)."

    def handle(self, *args, **options):
        result = reset_demo_data()
        self.stdout.write(self.style.SUCCESS(f'Demo tiklandi: {result}'))
