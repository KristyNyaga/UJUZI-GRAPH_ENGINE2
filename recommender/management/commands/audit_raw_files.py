import csv
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Audits the ESCO Hierarchy CSV directly against the ESCO Skills CSV.'

    def handle(self, *args, **options):
        # ==========================================
        # FILE PATH CONFIGURATION
        # ==========================================
        # Update these to match your exact filenames and paths
        RAW_SKILLS_PATH = 'new_global_weighted_skills.csv' 
        RAW_HIERARCHY_PATH = 'broaderRelationsSkillPillar_en.csv'
        
        self.stdout.write(self.style.WARNING("Booting Pure File Auditor..."))

        # 1. Load all Concept URIs from the raw Skills file into a Set
        raw_skill_uris = set()
        try:
            with open(RAW_SKILLS_PATH, mode='r', encoding='utf-8') as skill_file:
                reader = csv.DictReader(skill_file)
                for row in reader:
                    # ESCO usually uses 'conceptUri' in the skills file
                    uri = row.get('conceptUri') or row.get('concept_uri')
                    if uri:
                        raw_skill_uris.add(uri)
                        
            self.stdout.write(self.style.SUCCESS(f"Loaded {len(raw_skill_uris)} unique URIs directly from {RAW_SKILLS_PATH}"))
            
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find skills file at {RAW_SKILLS_PATH}"))
            return

        # 2. Scan the Hierarchy file and cross-reference
        ghost_count = 0
        total_rows = 0

        self.stdout.write(self.style.WARNING(f"Scanning hierarchy file: {RAW_HIERARCHY_PATH}..."))
        try:
            with open(RAW_HIERARCHY_PATH, mode='r', encoding='utf-8') as hierarchy_file:
                reader = csv.DictReader(hierarchy_file)
                
                for row in reader:
                    total_rows += 1
                    broader_uri = row.get('broaderUri') or row.get('broader_uri') 
                    
                    if broader_uri and broader_uri not in raw_skill_uris:
                        ghost_count += 1

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find hierarchy file at {RAW_HIERARCHY_PATH}"))
            return

        # 3. Print the Thesis Report
        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("    SOURCE DATA AUDIT: ESCO FILE-TO-FILE INTEGRITY      "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Total Hierarchy Relationships Scanned: {total_rows}")
        self.stdout.write(self.style.ERROR(f"Total 'Ghost Parents' Missing from Source: {ghost_count}"))
        self.stdout.write("--------------------------------------------------------")
        
        error_rate = (ghost_count / total_rows) * 100 if total_rows > 0 else 0
        self.stdout.write(f"ESCO Native File Referential Error Rate:   {error_rate:.2f}%")
        self.stdout.write(self.style.SUCCESS("========================================================\n"))