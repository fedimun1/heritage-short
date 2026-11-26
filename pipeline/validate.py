"""Stage 0: validate the storyboard against the schema, enforce the consent gate, scan for secrets."""
import re
import sys

from .common import ROOT, load_storyboard

SECRET_PATTERNS = [r"AIza[0-9A-Za-z_\-]{35}", r"cfut_[0-9A-Za-z]{20,}", r"hf_[0-9A-Za-z]{30,}"]
SKIP_DIRS = {".git", "outputs", "__pycache__", ".venv"}


def secret_scan() -> list:
    hits = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix in {".png", ".jpg", ".mp4", ".wav", ".mp3", ".pdf"}:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pat in SECRET_PATTERNS:
            if re.search(pat, text):
                hits.append(str(p.relative_to(ROOT)))
    return hits


def main() -> int:
    sb = load_storyboard()  # raises on schema violation
    words = sum(len(s["narration"]["text_en"].split()) for s in sb["shots"])
    floor = sum(s["min_duration_s"] for s in sb["shots"])
    print(f'storyboard OK: {len(sb["shots"])} shots, {words} subtitle words, '
          f"min picture time {floor}s (+3s end card)")
    if "PLACEHOLDER" in sb["title"]:
        print("  WARNING: storyboard still contains PLACEHOLDER story text. Replace it with your own.")

    if sb["consent"]["real_person_appears"]:
        ethics = (ROOT / "ETHICS.md").read_text(encoding="utf-8").lower() if (ROOT / "ETHICS.md").exists() else ""
        if "[x] consent recorded" not in ethics:
            print("CONSENT GATE FAILED: a real person appears or is voiced but ETHICS.md has no "
                  "'[x] consent recorded' entry. Refusing to run.")
            return 2

    hits = secret_scan()
    if hits:
        print("SECRET SCAN FAILED: possible API key in " + ", ".join(hits))
        return 3
    print("secret scan OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
