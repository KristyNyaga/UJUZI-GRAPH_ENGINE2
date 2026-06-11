from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "index.html"
t = p.read_text(encoding="utf-8")

t = t.replace("'\U0001fa6a'", "'\U0001faaa'")

old1 = (
    "    ? `<span style=\"font-size:11px;color:var(--ujuzi-muted);\">Explicit PhraseMatcher + SBERT + NER "
    "\u2192 <span style=\"color:var(--ujuzi-blue);\">${skills.length} explicit skills</span></span>`"
)
new1 = (
    "    ? `<span style=\"font-size:11px;color:var(--ujuzi-muted);\">"
    "<span style=\"color:var(--ujuzi-blue);font-weight:600;\">Explicit</span> "
    "\u00b7 PhraseMatcher + SBERT + NER \u2192 "
    "<span style=\"color:var(--ujuzi-blue);\">${skills.length} skills</span></span>`"
)
old2 = (
    "    : `<span style=\"font-size:11px;color:var(--ujuzi-muted);\">Implicit Rules (${ruleN}) + SBERT semantic "
    "(${sbertN}) on experience bullets \u2192 "
    "<span style=\"color:var(--ujuzi-amber);\">${skills.length} implicit skills</span></span>`;"
)
new2 = (
    "    : `<span style=\"font-size:11px;color:var(--ujuzi-muted);\">"
    "<span style=\"color:var(--ujuzi-amber);font-weight:600;\">Implicit</span> "
    "\u00b7 Rules (${ruleN}) + SBERT semantic (${sbertN}) \u2192 "
    "<span style=\"color:var(--ujuzi-amber);\">${skills.length} skills</span></span>`;"
)

t = t.replace(old1, new1).replace(old2, new2)
p.write_text(t, encoding="utf-8")
(ROOT / "frontend" / "index.html").write_text(t, encoding="utf-8")
print("polish done")
