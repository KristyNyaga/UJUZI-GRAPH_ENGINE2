from pathlib import Path
lines = Path(r"c:\Users\dell\Desktop\ujuzi-graph\index.html").read_text(encoding="utf-8").splitlines()
for n in [515,516,517,520,533,560,583,591]:
    line = lines[n]
    bad = any(c in line for c in "\u00e2\u00c2\u00f0") or "â" in line or "Â" in line
    print(f"L{n+1} bad={bad} {line[:90]!r}")
