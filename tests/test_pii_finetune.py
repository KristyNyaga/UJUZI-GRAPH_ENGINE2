import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import services.pii_redaction as m

importlib.reload(m)

cv = """Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789
Lead Software Engineer — Equity Bank Kenya
Led a team of 6 engineers at Safaricom PLC in Westlands.
KRA PIN: A123456789B"""

orgs = ["Equity Bank Kenya", "Equity Bank", "Safaricom PLC", "Safaricom"]
r, log, eng = m.redact_pii_presidio(cv, ["Wanjiku", "Mwangi", "Jane"], orgs)
print("Engine:", eng)
print("PII count:", len(log))
for x in log:
    print(f"  {x['tag']:22} {x['entity_type']:18} score={x.get('score', '?'):>4}  '{x['original']}'")
print("---")
print(r)
