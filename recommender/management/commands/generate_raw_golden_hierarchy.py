import csv
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Generates a clean hierarchy CSV using only the raw ESCO CSV files (No DB).'

    def handle(self, *args, **options):
        # ==========================================
        # FILE PATH CONFIGURATION
        # ==========================================
        # Pointing strictly to your raw files
        RAW_SKILLS_PATH = 'new_global_weighted_skills.csv'
        RAW_HIERARCHY_PATH = 'broaderRelationsSkillPillar_en.csv' 
        
        # The output destination
        GOLDEN_OUTPUT_PATH = 'golden_raw_hierarchy.csv'

        self.stdout.write(self.style.WARNING("Booting Pure ETL Pipeline. Loading valid nodes..."))

        # 1. The Source of Truth: Extract URIs directly from your specific skills CSV
        valid_skill_uris = set()
        try:
            with open(RAW_SKILLS_PATH, mode='r', encoding='utf-8') as skill_file:
                reader = csv.DictReader(skill_file)
                for row in reader:
                    # Catch the URI regardless of how the header is formatted
                    uri = row.get('conceptUri') or row.get('concept_uri')
                    if uri:
                        valid_skill_uris.add(uri)
                        
            self.stdout.write(self.style.SUCCESS(f"Loaded {len(valid_skill_uris)} valid skills into memory from {RAW_SKILLS_PATH}"))
            
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find skills file at {RAW_SKILLS_PATH}"))
            return

        valid_edges = []
        total_rows = 0

        # 2. Process the Raw Hierarchy against the Memory Set
        self.stdout.write(self.style.WARNING(f"Scanning raw hierarchy: {RAW_HIERARCHY_PATH}..."))
        try:
            with open(RAW_HIERARCHY_PATH, mode='r', encoding='utf-8') as hierarchy_file:
                reader = csv.DictReader(hierarchy_file)
                
                for row in reader:
                    total_rows += 1
                    
                    child_uri = row.get('conceptUri') or row.get('concept_uri')
                    parent_uri = row.get('broaderUri') or row.get('broader_uri') 

                    # THE PURE FILE FILTER: Both the child and the parent must exist in your skills set
                    if child_uri in valid_skill_uris and parent_uri in valid_skill_uris:
                        valid_edges.append({
                            'specific_skill_uri': child_uri,
                            'broader_skill_uri': parent_uri
                        })

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find the hierarchy file at {RAW_HIERARCHY_PATH}"))
            return

        # 3. Write the Golden Dataset
        self.stdout.write(self.style.WARNING(f"Writing validated relationships to {GOLDEN_OUTPUT_PATH}..."))
        with open(GOLDEN_OUTPUT_PATH, mode='w', newline='', encoding='utf-8') as out_file:
            writer = csv.DictWriter(out_file, fieldnames=['specific_skill_uri', 'broader_skill_uri'])
            writer.writeheader()
            writer.writerows(valid_edges)

        # 4. Print Pipeline Report
        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("    PURE ETL PIPELINE: GOLDEN HIERARCHY GENERATED       "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Raw Relationships Scanned: {total_rows}")
        self.stdout.write(f"Valid Relationships Saved: {len(valid_edges)}")
        
        dropped = total_rows - len(valid_edges)
        self.stdout.write(self.style.ERROR(f"Dropped (Abstract Groups/Missing Nodes): {dropped}"))
        self.stdout.write(self.style.SUCCESS(f"Output File: {GOLDEN_OUTPUT_PATH}"))
        self.stdout.write(self.style.SUCCESS("========================================================\n"))