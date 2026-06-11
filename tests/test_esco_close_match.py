"""ESCO close-match helpers (no SBERT model load)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ujuzi_graph.services.esco_close_match import (
    apply_manual_close_match,
    build_local_embed_text,
    load_esco_candidates,
    match_type,
    resolve_matching_uri,
)


def test_resolve_matching_uri_prefers_direct_esco():
    meta = {
        "esco_uri": "http://data.europa.eu/esco/skill/direct",
        "close_match_esco_uri": "http://data.europa.eu/esco/skill/close",
    }
    assert resolve_matching_uri(meta) == meta["esco_uri"]
    assert match_type(meta) == "esco"


def test_resolve_matching_uri_falls_back_to_close_match():
    meta = {
        "esco_uri": None,
        "close_match_esco_uri": "http://data.europa.eu/esco/skill/close",
    }
    assert resolve_matching_uri(meta) == meta["close_match_esco_uri"]
    assert match_type(meta) == "close_match"


def test_build_local_embed_text_includes_alts_and_category():
    text = build_local_embed_text({
        "preferredLabel": "M-Pesa",
        "altLabels": "mpesa|mobile money",
        "category": "Fintech",
    })
    assert "M-Pesa" in text
    assert "mobile money" in text
    assert "Fintech" in text


def test_manual_close_match_mpesa():
    hit = apply_manual_close_match("M-Pesa")
    assert hit is not None
    assert hit["close_match_label"] == "process payments"
    assert "bdcac0c8" in hit["close_match_esco_uri"]


def test_load_esco_candidates_includes_payment_supplements():
    rows = load_esco_candidates()
    labels = {r["preferredLabel"].lower() for r in rows}
    assert "process payments" in labels
    assert "core banking software" in labels
