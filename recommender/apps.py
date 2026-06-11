from django.apps import AppConfig
import sys

class RecommenderConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'recommender'

    def ready(self):
        import os

        # runserver only; skip reloader parent so PostgreSQL graph loads once.
        if "runserver" not in sys.argv or os.environ.get("RUN_MAIN") != "true":
            return
        from .graph_builder import build_memory_graph

        build_memory_graph()
