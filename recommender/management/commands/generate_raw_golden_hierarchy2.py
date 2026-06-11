import csv
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Generates a clean hierarchy CSV with URIs AND Human-Readable Names.'

    def handle(self, *args, **options):
        # ==========================================
        # FILE PATH CONFIGURATION
        # ==========================================
        RAW_SKILLS_PATH = 'new_global_weighted_skills.csv'
        RAW_HIERARCHY_PATH = 'broaderRelationsSkillPillar_en.csv' 
        
        # The output destination
        GOLDEN_OUTPUT_PATH = 'golden_raw_hierarchy_with_names.csv'

        self.stdout.write(self.style.WARNING("Booting Pure ETL Pipeline. Loading valid nodes and names..."))

        # 1. THE UPGRADE: Use a Dictionary to map URIs to their actual names
        valid_skills_map = {}
        try:
            with open(RAW_SKILLS_PATH, mode='r', encoding='utf-8') as skill_file:
                reader = csv.DictReader(skill_file)
                for row in reader:
                    uri = row.get('conceptUri') or row.get('concept_uri')
                    # ESCO usually uses 'preferredLabel' or 'preferred_label'
                    name = row.get('preferredLabel') or row.get('preferred_label') or 'Unknown Skill Name'
                    
                    if uri:
                        valid_skills_map[uri] = name
                        
            self.stdout.write(self.style.SUCCESS(f"Loaded {len(valid_skills_map)} valid skills into memory from {RAW_SKILLS_PATH}"))
            
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find skills file at {RAW_SKILLS_PATH}"))
            return

        valid_edges = []
        total_rows = 0

        # 2. Process the Raw Hierarchy against the Dictionary
        self.stdout.write(self.style.WARNING(f"Scanning raw hierarchy: {RAW_HIERARCHY_PATH}..."))
        try:
            with open(RAW_HIERARCHY_PATH, mode='r', encoding='utf-8') as hierarchy_file:
                reader = csv.DictReader(hierarchy_file)
                
                for row in reader:
                    total_rows += 1
                    
                    child_uri = row.get('conceptUri') or row.get('concept_uri')
                    parent_uri = row.get('broaderUri') or row.get('broader_uri') 

                    # THE FILTER: Both URIs must exist in our Dictionary keys
                    if child_uri in valid_skills_map and parent_uri in valid_skills_map:
                        valid_edges.append({
                            'specific_skill_uri': child_uri,
                            'specific_skill_name': valid_skills_map[child_uri], # Extract the name!
                            'broader_skill_uri': parent_uri,
                            'broader_skill_name': valid_skills_map[parent_uri]  # Extract the name!
                        })

        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"Could not find the hierarchy file at {RAW_HIERARCHY_PATH}"))
            return

        # 3. THE UPGRADE: Write the Golden Dataset with the new Name columns
        self.stdout.write(self.style.WARNING(f"Writing validated relationships to {GOLDEN_OUTPUT_PATH}..."))
        with open(GOLDEN_OUTPUT_PATH, mode='w', newline='', encoding='utf-8') as out_file:
            # We added the two name columns to the CSV headers
            fieldnames = ['specific_skill_uri', 'specific_skill_name', 'broader_skill_uri', 'broader_skill_name']
            writer = csv.DictWriter(out_file, fieldnames=fieldnames)
            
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