"""Build Component 1 reference PDF from docs/Component_1_Reference.md"""
from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MD = ROOT / "docs" / "Component_1_Reference.md"
DEFAULT_PDF = ROOT / "docs" / "Component_1_Reference.pdf"


class ReferencePDF(FPDF):
    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, "Ujuzi Graph - Component 1 Reference", align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _sanitize(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2192": "->",
        "\u2190": "<-",
        "\u2022": "-",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _write_wrapped(pdf: ReferencePDF, text: str, size: int = 10, bold: bool = False) -> None:
    style = "B" if bold else ""
    pdf.set_font("Helvetica", style, size)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(0, size * 0.45, _sanitize(text))
    pdf.ln(2)


def _write_code_block(pdf: ReferencePDF, lines: list[str]) -> None:
    pdf.set_fill_color(245, 245, 245)
    pdf.set_font("Courier", size=8)
    pdf.set_text_color(40, 40, 40)
    block = "\n".join(lines)
    pdf.multi_cell(0, 4.5, _sanitize(block), fill=True)
    pdf.ln(3)


def build_pdf(md_path: Path | None = None, pdf_path: Path | None = None) -> Path:
    md_path = md_path or DEFAULT_MD
    pdf_path = pdf_path or DEFAULT_PDF
    text = md_path.read_text(encoding="utf-8")
    pdf = ReferencePDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    in_code = False
    code_lines: list[str] = []
    table_rows: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.rstrip()

        if line.startswith("```"):
            if in_code:
                _write_code_block(pdf, code_lines)
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not line.strip():
            if table_rows:
                for row in table_rows:
                    _write_wrapped(pdf, row, size=9)
                table_rows = []
                pdf.ln(1)
            continue

        if line.startswith("# "):
            pdf.ln(2)
            _write_wrapped(pdf, line[2:].strip(), size=16, bold=True)
            continue

        if line.startswith("## "):
            pdf.ln(3)
            _write_wrapped(pdf, line[3:].strip(), size=13, bold=True)
            continue

        if line.startswith("### "):
            pdf.ln(2)
            _write_wrapped(pdf, line[4:].strip(), size=11, bold=True)
            continue

        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= {"-", ":", " "} for c in cells):
                continue
            table_rows.append("  |  ".join(cells))
            continue

        if line.startswith("- "):
            _write_wrapped(pdf, f"  - {line[2:]}", size=10)
            continue

        if line.startswith("**") and line.endswith("**"):
            _write_wrapped(pdf, line.strip("*"), size=10, bold=True)
            continue

        _write_wrapped(pdf, line, size=10)

    if table_rows:
        for row in table_rows:
            _write_wrapped(pdf, row, size=9)

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(pdf_path))
    return pdf_path


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "walkthrough":
        out = build_pdf(
            ROOT / "docs" / "Sample_CV_Walkthrough.md",
            ROOT / "docs" / "Sample_CV_Walkthrough.pdf",
        )
    else:
        out = build_pdf()
    print(f"Wrote {out}")
