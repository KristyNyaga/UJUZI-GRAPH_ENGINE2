import csv
from django.core.management.base import BaseCommand
from recommender.models import EscoSkill

class Command(BaseCommand):
    help = 'Audits the raw ESCO CSV against the Database to count Ghost Parents.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Booting Data Auditor. Loading database into memory..."))

        # 1. Load all valid, surviving Skill URIs from the database into a highly-optimized Set (O(1) lookup)
        valid_db_uris = set(EscoSkill.objects.values_list('skill_uri', flat=True))
        self.stdout.write(f"Loaded {len(valid_db_uris)} valid skills from Postgres.")

        # ==========================================
        # FILE PATH CONFIGURATION
        # ==========================================
        # Update this path to point exactly to where your raw ESCO skill hierarchy CSV is located
        RAW_CSV_PATH = 'broaderRelationsSkillPillar_en.csv' 
        
        ghost_count = 0
        total_rows = 0

        self.stdout.write(self.style.WARNING(f"Scanning raw file: {RAW_CSV_PATH}..."))

        # 2. Read the raw CSV and cross-reference
        try:
            with open(RAW_CSV_PATH, mode='r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                # Check what your CSV column headers actually are (usually broaderUri or broader_uri)
                # Adjust 'broaderUri' below if your CSV header is named differently
                for row in reader:
                    total_rows += 1
                    broader_uri = row.get('broaderUri') or row.get('broader_uri') 
                    
                    if broader_uri and broader_uri not in valid_db_uris:
                        ghost_count += 1

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find the CSV file at {RAW_CSV_PATH}"))
            return

        # 3. Print the Thesis Report
        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("    DATA INTEGRITY AUDIT: ESCO TAXONOMY ORPHANS         "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Total Hierarchy Relationships Scanned: {total_rows}")
        self.stdout.write(self.style.ERROR(f"Total 'Ghost Parents' Discovered:      {ghost_count}"))
        self.stdout.write("--------------------------------------------------------")
        
        error_rate = (ghost_count / total_rows) * 100 if total_rows > 0 else 0
        self.stdout.write(f"ESCO Dataset Referential Error Rate:   {error_rate:.2f}%")
        self.stdout.write(self.style.SUCCESS("========================================================\n"))