"""Download all-MiniLM-L6-v2 into models/ (handles SSL issues on some Windows setups)."""
from __future__ import annotations

import os
import ssl
from pathlib import Path

# Must run before huggingface_hub / requests import paths.
ssl._create_default_https_context = ssl._create_unverified_context  # noqa: SLF001
os.environ["HF_HUB_DISABLE_SSL_VERIFY"] = "1"
os.environ["CURL_CA_BUNDLE"] = ""
os.environ["REQUESTS_CA_BUNDLE"] = ""

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "models" / "all-MiniLM-L6-v2"
REPO = "sentence-transformers/all-MiniLM-L6-v2"


def _download_via_hub() -> None:
    from huggingface_hub import snapshot_download

    if DEST.exists():
        import shutil
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {REPO} via huggingface_hub -> {DEST}")
    snapshot_download(
        repo_id=REPO,
        local_dir=str(DEST),
        local_dir_use_symlinks=False,
    )


def _download_via_sentence_transformers() -> None:
    from sentence_transformers import SentenceTransformer

    DEST.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {REPO} via sentence-transformers -> {DEST}")
    model = SentenceTransformer(REPO)
    model.save(str(DEST))


def main() -> None:
    try:
        _download_via_hub()
    except Exception as exc:
        print(f"huggingface_hub failed ({exc}); trying sentence-transformers...")
        _download_via_sentence_transformers()

    cfg = DEST / "config.json"
    if not cfg.is_file():
        raise SystemExit(
            "Download failed — config.json missing.\n"
            "Use browser: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2\n"
            "Download all files into models/all-MiniLM-L6-v2/"
        )
    print(f"OK — {len(list(DEST.rglob('*')))} files in {DEST}")


if __name__ == "__main__":
    main()
