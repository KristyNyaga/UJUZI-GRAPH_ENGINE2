"""Fix mojibake in index.html and sync frontend/index.html."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "index.html"

REPLACEMENTS = [
    ("\u00e2\u201d\u20ac\u00e2\u201d\u20ac", "\u2500\u2500"),  # box double
    ("\u00e2\u201d\u20ac", "\u2500"),                          # box single
    ("\u00e2\u2022\u0090\u00e2\u2022\u0090", "\u2550\u2550"),  # double line
    ("\u00e2\u2022\u0090", "\u2550"),                          # double line single
    ("\u00e2\u20ac\u201d", "\u2014"),                          # em dash
    ("\u00e2\u20ac\u201c", "\u2013"),                          # en dash
    ("\u00e2\u20ac\u00a6", "\u2026"),                          # ellipsis
    ("\u00c2\u00b7", "\u00b7"),                                # middle dot
    ("\u00e2\u2020\u2019", "\u2192"),                          # right arrow
    ("\u00e2\u2020\u2122", "\u2199"),                          # down-left arrow
    ("\u00e2\u0178\u00b3", "\u27f3"),                          # rotating arrow
    # tag icons
    ("'\u00f0\u0178\u2018\u00a4'", "'\U0001f464'"),            # person
    ("'\u00e2\u0153\u2030\u00ef\u00b8\u008f'", "'\u2709\ufe0f'"),  # email
    ("'\u00f0\u0178\u201c\u017e'", "'\U0001f4de'"),            # phone
    ("'\u00f0\u0178\u201c\u008d'", "'\U0001f4cd'"),            # pin
    ("'\u00f0\u0178\u008f\u00a2'", "'\U0001f3e2'"),            # building
    ("'\u00f0\u0178\u201d\u2014'", "'\U0001f517'"),            # link
    ("'\u00f0\u0178\u2019\u00bc'", "'\U0001f4bc'"),            # briefcase
    ("'\u00f0\u0178\u0090\u00b1'", "'\U0001f431'"),            # cat
    ("'\u00f0\u0178\u00aa\u00aa'", "'\U0001fa6a'"),            # id card
    ("'\u00f0\u0178\u201d\u2019'", "'\U0001f512'"),            # lock
    ("'\u00f0\u0178\u201d\u00b5'", "'\U0001f535'"),            # blue circle
    ("'\u00f0\u0178\u0178\u00a1'", "'\U0001f7e1'"),            # yellow circle
    ("      \u00f0\u0178\u201c\u2039 Copy JSON", "      Copy JSON"),
]


def fix_text(text: str) -> str:
    for bad, good in REPLACEMENTS:
        text = text.replace(bad, good)
    return text


def suspicious(line: str) -> bool:
    return any(
        ch in line
        for ch in (
            "\u00e2",
            "\u00c2",
            "\u00f0",
            "\u0178",
            "\u0090",
            "\u008f",
            "\u008d",
        )
    )


def main() -> None:
    original = PATH.read_text(encoding="utf-8-sig")
    fixed = fix_text(original)

    remaining = [
        f"{i}: {line[:120]!r}"
        for i, line in enumerate(fixed.splitlines(), 1)
        if suspicious(line)
    ]

    PATH.write_text(fixed, encoding="utf-8")
    (ROOT / "frontend" / "index.html").write_text(fixed, encoding="utf-8")

    report = ROOT / "encoding_fix_report.txt"
    report.write_text(
        f"Remaining suspicious lines: {len(remaining)}\n\n" + "\n".join(remaining),
        encoding="utf-8",
    )
    print(f"Done. {len(remaining)} suspicious lines remain.")


if __name__ == "__main__":
    main()
