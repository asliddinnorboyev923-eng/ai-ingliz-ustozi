from django.core.management.base import BaseCommand

from apps.content.loader import load_all


class Command(BaseCommand):
    help = "content/ papkasidagi YAML darslar, testlar, rubrikalar va mock imtihonlarni bazaga yuklaydi."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=None, help="Kontent papkasi (standart: CONTENT_DIR)")

    def handle(self, *args, **opts):
        result = load_all(opts["dir"])
        self.stdout.write(self.style.SUCCESS(f"Yuklandi: {result}"))
