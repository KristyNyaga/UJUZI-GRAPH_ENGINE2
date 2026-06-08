from django.apps import AppConfig
import sys

class RecommenderConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'recommender'

    def ready(self):
        # This prevents the graph from loading multiple times during Django's startup checks
        # or when running simple management commands like 'makemigrations'
        if 'runserver' in sys.argv:
            from .graph_builder import build_memory_graph
            build_memory_graph()
