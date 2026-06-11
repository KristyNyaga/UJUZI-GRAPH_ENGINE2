from django.apps import AppConfig


class CvPipelineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cv_pipeline"
    verbose_name = "CV Skill Pipeline"

    def ready(self) -> None:
        import os

        from django.conf import settings

        # Django runserver loads apps twice (reloader parent + worker) — warm up once.
        if os.environ.get("RUN_MAIN") != "true":
            return
        if not getattr(settings, "WARMUP_ENABLED", True):
            return
        try:
            from ujuzi_graph.services.skill_extraction import warmup_layer2
            from ujuzi_graph.taxonomy.loader import EXTRACTION_TAXONOMY, TAXONOMY

            match_tax = EXTRACTION_TAXONOMY if EXTRACTION_TAXONOMY else TAXONOMY
            print(f"[INFO] Warming up Layer 2 ({len(match_tax)} extraction entries)...")
            warmup_layer2(match_tax)
            print("[INFO] Layer 2 warm-up complete.")
        except Exception as exc:
            print(f"[WARN] Layer 2 warm-up skipped: {exc}")
