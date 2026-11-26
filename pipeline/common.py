"""Shared helpers: storyboard loading + validation, content-hash caching, retries, call logging.

Every stage goes through `run_cached`, which is what makes a re-run regenerate only what changed
and writes exactly one line per model call (or cache hit) to runs.jsonl.
"""
import hashlib
import json
import os
import pathlib
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RUNS = ROOT / "runs.jsonl"

# Aspect ratios delivered. Keyframes are square with the subject centred so both crops work.
ASPECTS = {"vertical": (1080, 1920), "horizontal": (1920, 1080)}
FPS = 24
END_CARD_S = 3


def offline() -> bool:
    """OFFLINE=1 forces local fallbacks (no network calls). Missing API keys also trigger fallbacks."""
    return os.environ.get("OFFLINE", "") == "1"


def load_storyboard() -> dict:
    import jsonschema

    sb = json.loads((ROOT / "storyboard.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "schema" / "storyboard.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(sb, schema)
    ids = [s["id"] for s in sb["shots"]]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate shot ids")
    return sb


def sha(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        if isinstance(p, (dict, list)):
            p = json.dumps(p, sort_keys=True, ensure_ascii=False)
        if isinstance(p, pathlib.Path):
            p = p.read_bytes() if p.exists() else b"missing"
        if isinstance(p, str):
            p = p.encode("utf-8")
        h.update(p if isinstance(p, bytes) else str(p).encode())
        h.update(b"\x00")
    return h.hexdigest()[:16]


def log_call(stage, model, shot=None, params=None, seed=None, latency_s=0.0, cost_usd=0.0,
             cache="miss", ok=True, mode="live", note=""):
    """Append one line to runs.jsonl. mode is 'live' (real model call) or 'fallback' (local, no model)."""
    rec = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "stage": stage, "shot": shot, "model": model, "mode": mode,
        "params": params or {}, "seed": seed,
        "latency_s": round(latency_s, 3), "cost_usd": cost_usd,
        "cache": cache, "ok": ok, "note": note,
    }
    with RUNS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def retry(fn, tries=3, base=2.0, what="call"):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - deliberate: any provider failure is retryable
            last = e
            wait = base * (2 ** i)
            print(f"  [retry {i + 1}/{tries}] {what} failed: {e!r}; sleeping {wait:.0f}s")
            if i < tries - 1:
                time.sleep(wait)
    raise last


def run_cached(stage, model, out_path: pathlib.Path, key_inputs, produce, shot=None, params=None,
               seed=None, mode="live", cost_usd=0.0, note=""):
    """If out_path exists and its stored hash matches key_inputs, skip. Else produce() and log."""
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    key = sha(*key_inputs) if isinstance(key_inputs, (list, tuple)) else sha(key_inputs)
    side = out_path.with_suffix(out_path.suffix + ".hash")
    if out_path.exists() and side.exists() and side.read_text().strip() == key:
        log_call(stage, model, shot, params, seed, 0.0, 0.0, cache="hit", mode=mode, note="unchanged inputs")
        print(f"  [{stage}] {shot or ''} cache hit")
        return out_path, True
    t0 = time.time()
    produce()
    dt = time.time() - t0
    if not out_path.exists():
        raise RuntimeError(f"{stage} {shot}: produce() did not create {out_path}")
    side.write_text(key)
    log_call(stage, model, shot, params, seed, dt, cost_usd, cache="miss", mode=mode, note=note)
    print(f"  [{stage}] {shot or ''} generated in {dt:.1f}s ({mode})")
    return out_path, False


def ff(*args, what="ffmpeg"):
    """Run ffmpeg quietly; raise with the tail of stderr on failure."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{what} failed: {r.stderr[-800:]}")


def probe_duration(path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


def shot_prompt(sb, shot) -> str:
    """Image prompt = shot text with {character} expanded + the locked style block."""
    text = shot["image_prompt"].replace("{character}", sb["character"]["description"])
    return f'{text}. {sb["style_block"]}'
