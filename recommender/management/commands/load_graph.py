# Bulk loads the ESCO graph data into PostgreSQL
import pandas as pd
import numpy as np
from django.conf import settings
from django.core.management.base import BaseCommand
from recommender.models import EscoSkill, EscoOccupation, OccupationRequirement, SkillHierarchy


class Command(BaseCommand):
    help = 'Bulk loads the ESCO graph data into PostgreSQL'

    def _csv(self, name: str) -> str:
        return str(settings.BASE_DIR / "data" / "career_graph" / name)

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING('Wiping existing taxonomy data...'))
        # We wipe the tables first so you can re-run this script safely without duplicates
        SkillHierarchy.objects.all().delete()
        OccupationRequirement.objects.all().delete()
        EscoSkill.objects.all().delete()
        EscoOccupation.objects.all().delete()

        # ==========================================
        # 1. LOAD OCCUPATIONS
        # ==========================================
        self.stdout.write("Loading Occupations...")
        df_occ = pd.read_csv(self._csv("clean_it_occupations.csv")).replace({np.nan: None})
        
        occupations = [
            EscoOccupation(
                occupation_uri=row['conceptUri'],
                job_title=row['preferredLabel'],
                sector="IT", # You can adjust this if you have a sector column
                description=row.get('description', None)
            )
            for _, row in df_occ.iterrows()
        ]
        EscoOccupation.objects.bulk_create(occupations, batch_size=5000)
        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {len(occupations)} occupations.'))

        # ==========================================
        # 2. LOAD SKILLS
        # ==========================================
        self.stdout.write("Loading Skills...")
        df_skills = pd.read_csv(self._csv("new_global_weighted_skills.csv")).replace({np.nan: None})
        # --- THE FIX: IN-FLIGHT DEDUPLICATION ---
        initial_count = len(df_skills)
        df_skills = df_skills.drop_duplicates(subset=['conceptUri'], keep='first')
        dropped_count = initial_count - len(df_skills)
        
        if dropped_count > 0:
            self.stdout.write(self.style.WARNING(f"Cleaned up {dropped_count} duplicate URIs from the CSV."))
        # ----------------------------------------
        
        skills = [
            EscoSkill(
                skill_uri=row['conceptUri'],
                preferred_label=row['preferredLabel'],
                # alt_label=row.get('altLabels', None),
                skill_type=row.get('skillType') or 'skill/competence',
                adamic_adar_weight=row['adamic_weight']
            )
            for _, row in df_skills.iterrows()
        ]
        EscoSkill.objects.bulk_create(skills, batch_size=5000)
        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {len(skills)} skills.'))

        # ==========================================
        # 3. LOAD OCCUPATION REQUIREMENTS (Edges)
        # ==========================================
        self.stdout.write("Loading Occupation Requirements...")
        df_reqs = pd.read_csv(self._csv("clean_it_relations.csv")).replace({np.nan: None})
        
        requirements = [
            OccupationRequirement(
                # Django hack: Appending '_id' to the Foreign Key name lets us pass the raw URI string
                # directly without forcing Django to query the database for the object first.
                occupation_id=row['occupationUri'],
                skill_id=row['skillUri'],
                relation_type=row['relationType']
            )
            for _, row in df_reqs.iterrows()
        ]
        OccupationRequirement.objects.bulk_create(requirements, batch_size=2000)
        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {len(requirements)} requirements.'))

        # ==========================================
        # 4. LOAD SKILL HIERARCHY (Edges)
        # ==========================================
        self.stdout.write("Loading Skill Hierarchy...")
        df_hier = pd.read_csv(self._csv("broaderRelationsSkillPillar_en.csv")).replace({np.nan: None})

        # --- THE FIX: FILTER OUT NON-IT EDGES ---
        # df_skills is still in memory from Section 2. We grab all the valid URIs.
        valid_skill_uris = set(df_skills['conceptUri'])
        
        initial_edges = len(df_hier)
        
        # Keep only the rows where BOTH the broader and narrower skills exist in our database
        df_hier = df_hier[
            df_hier['broaderUri'].isin(valid_skill_uris) & 
            df_hier['conceptUri'].isin(valid_skill_uris)
        ]
        
        dropped_edges = initial_edges - len(df_hier)
        if dropped_edges > 0:
            self.stdout.write(self.style.WARNING(f"Ignored {dropped_edges} non-IT hierarchy edges."))
        # ----------------------------------------
        
        hierarchies = [
            SkillHierarchy(
                broader_skill_id=row['broaderUri'],
                specific_skill_id=row['conceptUri'],
                edge_type="broader/narrower"
            )
            for _, row in df_hier.iterrows()
        ]
        SkillHierarchy.objects.bulk_create(hierarchies, batch_size=2000)
        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {len(hierarchies)} hierarchy relationships.'))

        self.stdout.write(self.style.SUCCESS('GRAPH DATABASE INITIALIZATION COMPLETE!'))