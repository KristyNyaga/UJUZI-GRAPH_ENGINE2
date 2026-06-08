from django.core.management.base import BaseCommand
from recommender.models import EscoSkill, OccupationRequirement

class Command(BaseCommand):
    help = 'Audits the database for missing Adamic/Adar weights.'

    def handle(self, *args, **options):
        self.stdout.write("Running Database Audit...")
        
        missing_total = EscoSkill.objects.filter(adamic_adar_weight__isnull=True).count()
        self.stdout.write(f"Total skills missing weights: {missing_total}")

        corrupted_requirements = OccupationRequirement.objects.filter(skill__adamic_adar_weight__isnull=True).count()
        
        if corrupted_requirements > 0:
            self.stdout.write(self.style.ERROR(f"DANGER: {corrupted_requirements} job requirements are corrupted!"))
        else:
            self.stdout.write(self.style.SUCCESS("Database is healthy. No corrupted requirements."))