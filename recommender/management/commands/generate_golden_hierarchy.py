import csv
from django.core.management.base import BaseCommand
from recommender.models import EscoSkill

class Command(BaseCommand):
    help = 'Generates a clean, validated CSV of parent-child relationships.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Booting Data Pipeline. Loading valid nodes..."))

        # 1. The Source of Truth: Get exactly what is alive in Postgres right now
        valid_db_uris = set(EscoSkill.objects.values_list('skill_uri', flat=True))
        self.stdout.write(f"Loaded {len(valid_db_uris)} valid skills from Postgres.")

        # ==========================================
        # FILE PATH CONFIGURATION
        # ==========================================
        # Point this to your raw ESCO hierarchy file
        RAW_HIERARCHY_PATH = 'broaderRelationsSkillPillar_en.csv' 
        
        # This is where the new, perfect dataset will be saved
        GOLDEN_OUTPUT_PATH = 'golden_skill_hierarchy.csv'

        valid_edges = []
        total_rows = 0

        # 2. Process the Raw Hierarchy
        self.stdout.write(self.style.WARNING(f"Scanning raw hierarchy: {RAW_HIERARCHY_PATH}..."))
        try:
            with open(RAW_HIERARCHY_PATH, mode='r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                for row in reader:
                    total_rows += 1
                    
                    # ESCO usually uses 'conceptUri' for the child and 'broaderUri' for the parent
                    child_uri = row.get('conceptUri') or row.get('concept_uri')
                    parent_uri = row.get('broaderUri') or row.get('broader_uri') 

                    # THE FILTER: Only keep it if BOTH nodes exist in your database
                    if child_uri in valid_db_uris and parent_uri in valid_db_uris:
                        valid_edges.append({
                            'specific_skill_uri': child_uri,
                            'broader_skill_uri': parent_uri
                        })

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find the raw file at {RAW_HIERARCHY_PATH}"))
            return

        # 3. Write the Golden Dataset
        self.stdout.write(self.style.WARNING(f"Writing validated relationships to {GOLDEN_OUTPUT_PATH}..."))
        with open(GOLDEN_OUTPUT_PATH, mode='w', newline='', encoding='utf-8') as out_file:
            writer = csv.DictWriter(out_file, fieldnames=['specific_skill_uri', 'broader_skill_uri'])
            writer.writeheader()
            writer.writerows(valid_edges)

        # 4. Print Pipeline Report
        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("    DATA PIPELINE: GOLDEN HIERARCHY GENERATED           "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Raw Relationships Scanned: {total_rows}")
        self.stdout.write(f"Valid Relationships Saved: {len(valid_edges)}")
        
        dropped = total_rows - len(valid_edges)
        self.stdout.write(self.style.ERROR(f"Dropped (Missing Nodes):   {dropped}"))
        self.stdout.write(self.style.SUCCESS(f"Output File: {GOLDEN_OUTPUT_PATH}"))
        self.stdout.write(self.style.SUCCESS("========================================================\n"))