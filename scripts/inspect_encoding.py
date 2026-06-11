from pathlib import Path
from collections import Counter

text = Path(r"c:\Users\dell\Desktop\ujuzi-graph\index.html").read_text(encoding="utf-8-sig")
seqs = Counter()
for line in text.splitlines():
    if not any(ord(c) > 127 for c in line):
        continue
    i = 0
    while i < len(line):
        if ord(line[i]) > 127:
            j = i + 1
            while j < len(line) and ord(line[j]) > 127 and j - i < 6:
                j += 1
            seq = line[i:j]
            if any(c in seq for c in "âÂð"):
                seqs[seq] += 1
            i = j
        else:
            i += 1

out = []
for seq, count in seqs.most_common():
    codes = " ".join(f"U+{ord(c):04X}" for c in seq)
    out.append(f"{count:4d}  {codes}  {seq!r}")
Path(r"c:\Users\dell\Desktop\ujuzi-graph\encoding_seqs.txt").write_text("\n".join(out), encoding="utf-8")
print(len(seqs), "unique sequences")
