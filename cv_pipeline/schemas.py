"""Request/response schemas (parallel to component_2/recommender/forms.py)."""
from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel


class CVResponse(BaseModel):
    pipeline_id: str
    timestamp: str
    processing_time_ms: int
    layer_1_pii: Dict
    layer_2_extraction: Dict
    layer_3_normalized: List[Dict]
    layer_4_profile: Dict


class SkillForMatching(BaseModel):
    skill_name: str
    matching_uri: str
    match_type: str = "esco"


class CareerMatchRequest(BaseModel):
    skills_for_matching: List[SkillForMatching]
    top_n: int = 5
    pipeline_id: Optional[str] = None
    extraction_snapshot: Optional[Dict] = None
