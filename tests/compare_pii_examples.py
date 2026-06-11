"""Generate example PII outputs for documentation."""
import json
import re

SAMPLE = """Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789
Lead Software Engineer — Equity Bank Kenya
Led a team of 6 engineers at Safaricom PLC in Westlands.
KRA PIN: A123456789B"""

print("SAMPLE INPUT:")
print(SAMPLE)
print()

# 1. Presidio + spaCy (current production path)
from backend import redact_pii

r, log, eng = redact_pii(SAMPLE)
print("=== 1. Presidio + spaCy (UjuziGraph current) ===")
print("Engine:", eng)
print("PII items:", len(log))
for item in log:
    print(f"  {item['tag']}: '{item['original']}'")
print("Redacted preview:")
print(r[:350])
print()

# 2. spaCy only
import spacy

nlp = spacy.load("en_core_web_sm")
doc = nlp(SAMPLE)
print("=== 2. spaCy only (NER — no Presidio anonymization) ===")
print("Entities found:")
for ent in doc.ents:
    print(f"  {ent.label_}: '{ent.text}'")
print("Note: No automatic [REDACTED_*] tags; emails/phones/KRA PIN not detected by NER alone.")
print()

# 3. Presidio with blank spaCy (Presidio pattern recognizers only, no spaCy NER)
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
import spacy as sp
import os

blank_dir = os.path.join(os.path.dirname(__file__), "models", "en_blank")
if not os.path.isdir(blank_dir):
    sp.blank("en").to_disk(blank_dir)

ENTITY_TAG = {
    "EMAIL_ADDRESS": "[REDACTED_EMAIL]",
    "PHONE_NUMBER": "[REDACTED_PHONE]",
    "KENYAN_PHONE": "[REDACTED_PHONE]",
    "KRA_PIN": "[REDACTED_KRA_PIN]",
    "KENYAN_LOCATION": "[REDACTED_LOCATION]",
    "URL": "[REDACTED_URL]",
}

custom = [
    PatternRecognizer("KENYAN_PHONE", [Pattern("kp", r"\b(?:\+254|254|0)[\s\-]?(?:7\d{2}|1\d{2})[\s\-]?\d{3}[\s\-]?\d{3}\b", 0.95)]),
    PatternRecognizer("KRA_PIN", [Pattern("kra", r"\b[A-Z]\d{9}[A-Z]\b", 0.9)]),
    PatternRecognizer("KENYAN_LOCATION", [Pattern("loc", r"\b(?:Nairobi|Westlands|Kenya)\b", 0.85)]),
]

config = {"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": blank_dir}]}
engine = NlpEngineProvider(nlp_configuration=config).create_engine()
analyzer = AnalyzerEngine(nlp_engine=engine, supported_languages=["en"])
for rec in custom:
    analyzer.registry.add_recognizer(rec)

results = analyzer.analyze(text=SAMPLE, language="en")
ops = {k: OperatorConfig("replace", {"new_value": v}) for k, v in ENTITY_TAG.items()}
ops["DEFAULT"] = OperatorConfig("replace", {"new_value": "[REDACTED_PII]"})
redacted = AnonymizerEngine().anonymize(text=SAMPLE, analyzer_results=results, operators=ops).text

print("=== 3. Presidio only (blank spaCy — patterns + built-ins, no NER) ===")
print("PII items:", len(results))
for res in results:
    tag = ENTITY_TAG.get(res.entity_type, "[REDACTED_PII]")
    print(f"  {tag}: '{SAMPLE[res.start:res.end]}' ({res.entity_type})")
print("Redacted preview:")
print(redacted[:350])
print()
print("Note: PERSON/ORG (Jane Wanjiku, Safaricom) NOT detected without spaCy NER model.")
