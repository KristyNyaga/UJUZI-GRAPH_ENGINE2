"""Remove emoji/tag icons from index.html; use plain English only."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "index.html"
text = PATH.read_text(encoding="utf-8-sig")

# 1) Remove tagIcons + simplify PII summary
tag_start = text.find("  const tagIcons = {")
step1_marker = "  document.getElementById('step1-content').innerHTML = `"
step1_pos = text.find(step1_marker)
if tag_start == -1 or step1_pos == -1:
    raise SystemExit("tagIcons or step1 marker not found")

summary_block = """  const summaryItems = Object.entries(counts).map(([tag, count]) =>
    `<div class="pii-summary-item">
      <span class="pii-tag" style="font-size:10.5px;">${escHtml(tag)}</span>
      <span style="margin-left:auto;color:var(--ujuzi-muted);font-size:11px;font-family:var(--font-mono)">x${count}</span>
    </div>`
  ).join('');

"""
text = text[:tag_start] + summary_block + text[step1_pos:]

# 2) Step 2 legend
legend_start = text.find("  const method = tab === 'explicit'")
legend_end = text.find("  html += `<div style=\"margin-top:10px;", legend_start)
if legend_start != -1 and legend_end != -1:
    new_legend = """  const method = tab === 'explicit'
    ? `<span style="font-size:11px;color:var(--ujuzi-muted);">Explicit: PhraseMatcher + SBERT + NER found <span style="color:var(--ujuzi-blue);">${skills.length} skills</span></span>`
    : `<span style="font-size:11px;color:var(--ujuzi-muted);">Implicit: Rules (${ruleN}) + SBERT semantic (${sbertN}) found <span style="color:var(--ujuzi-amber);">${skills.length} skills</span></span>`;

"""
    text = text[:legend_start] + new_legend + text[legend_end:]

# 3) Copy JSON button
text = re.sub(
    r"(<button onclick=\"copyJSON\(\)\"[^>]*>)\s*[^<\n]*Copy JSON",
    r"\1\n      Copy JSON",
    text,
    count=1,
)

# 4) Processing loader — no symbol inside spin
text = re.sub(
    r"<div class=\"spin\">[^<]*</div><span style=\"font-size:13px;\">Processing[^<]*</span>",
    '<div class="spin"></div><span style="font-size:13px;">Processing...</span>',
    text,
)

# 5) Sample CV button label
text = re.sub(
    r"(onclick=\"loadSampleCV\(\)\"[^>]*>)\s*[^<]*Load sample Kenyan CV",
    r"\1Load sample Kenyan CV",
    text,
    count=1,
)

PATH.write_text(text, encoding="utf-8")
(ROOT / "frontend" / "index.html").write_text(text, encoding="utf-8")
print("Done: plain English UI applied")
