"""Summarise runs.jsonl per stage: calls, cache hits, total/mean latency, cost, live vs fallback. Prints a markdown table."""
import json
from collections import defaultdict

from .common import RUNS


def main():
    rows = [json.loads(l) for l in RUNS.read_text(encoding="utf-8").splitlines() if l.strip()]
    agg = defaultdict(lambda: {"miss": 0, "hit": 0, "lat": 0.0, "cost": 0.0, "modes": set(), "models": set()})
    for r in rows:
        a = agg[r["stage"]]
        a["hit" if r["cache"] == "hit" else "miss"] += 1
        a["lat"] += r["latency_s"]
        a["cost"] += r["cost_usd"]
        a["modes"].add(r["mode"])
        a["models"].add(r["model"])
    print("| stage | generated | cache hits | total latency (s) | mean (s) | cost (USD) | mode | model |")
    print("|---|---|---|---|---|---|---|---|")
    for st, a in agg.items():
        mean = a["lat"] / a["miss"] if a["miss"] else 0
        print(f'| {st} | {a["miss"]} | {a["hit"]} | {a["lat"]:.1f} | {mean:.2f} | {a["cost"]:.2f} | '
              f'{"/".join(sorted(a["modes"]))} | {", ".join(sorted(a["models"]))} |')
    print(f"\nTotal log lines: {len(rows)}")


if __name__ == "__main__":
    main()
