from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / "index.html"
lines = p.read_text(encoding="utf-8").splitlines(keepends=True)

start = None
end = None
for i, line in enumerate(lines):
    if line.strip() == "const tagIcons = {":
        start = i
    if start is not None and end is None and line.strip() == "};" and i > start:
        end = i
        break

if start is None or end is None:
    raise SystemExit("tagIcons block not found")

new_summary = """  const summaryItems = Object.entries(counts).map(([tag, count]) =>
    `<div class="pii-summary-item">
      <span class="pii-tag" style="font-size:10.5px;">${escHtml(tag)}</span>
      <span style="margin-left:auto;color:var(--ujuzi-muted);font-size:11px;font-family:var(--font-mono)">\u00d7${count}</span>
    </div>`
  ).join('');
"""

# Remove tagIcons block and blank line after it; replace summaryItems block
summary_start = end + 1
while summary_start < len(lines) and lines[summary_start].strip() == "":
    summary_start += 1

summary_end = summary_start
while summary_end < len(lines) and not (
    lines[summary_end].strip() == ").join('');" or lines[summary_end].strip().endswith(").join('');")
):
    summary_end += 1
if summary_end >= len(lines):
    raise SystemExit("summaryItems block not found")

new_lines = lines[:start] + [new_summary + "\n"] + lines[summary_end + 1 :]
text = "".join(new_lines)
p.write_text(text, encoding="utf-8")
(ROOT / "frontend" / "index.html").write_text(text, encoding="utf-8")
print("removed tagIcons")
