"""Compare the frozen blind tempo estimates with the researcher's tapped tempos.

The estimates come only from outputs/development/tempo/tempo_estimates_v1.json,
which is read, never changed, and checked against its recorded fingerprint. The
estimator is not run again.

The tapped tempos are an independent human reference, not ground truth: one
listener, one natural tempo per recording, with no alternative or uncertainty
recorded. They were revealed on 27 December 2026, after the blind run.

Tolerances, fixed before any comparison was calculated:

* MATCH, 4%: two tempos count as the same if they differ by 4% or less. This is
  the estimator's own ``match_tolerance``, and also the tolerance most often used
  to score tempo estimates in published evaluations.
* NEAR_EXACT, 1%: a ratio is called near-exact if it is within 1% of a simple
  ratio such as 2 or 1/2. Within 4% it is "approximate"; beyond 4%, "none".

Percentage error is (estimate - tapped) / tapped x 100.

Run from the repository root:
    .venv/bin/python scripts/compare_tempo_development.py
"""

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPO_DIR = ROOT / "outputs" / "development" / "tempo"
ESTIMATES = TEMPO_DIR / "tempo_estimates_v1.json"
ESTIMATES_SHA256 = "21433329e3a2a9d6f5da4bd98fb9e5e67435a126f31d363fe8c772755444e43f"
VERSION = "v1"
JSON_OUT = TEMPO_DIR / f"tempo_comparison_{VERSION}.json"
MD_OUT = TEMPO_DIR / f"tempo_comparison_{VERSION}.md"

MATCH = 0.04
NEAR_EXACT = 0.01
RATIOS = {"1/3": 1 / 3, "1/2": 1 / 2, "2/3": 2 / 3, "1": 1.0, "3/2": 3 / 2,
          "2": 2.0, "3": 3.0}

# The researcher's tapped tempos, as given on 27 December 2026.
TAPPED = {
    "dev01": {"label": "Drift Away", "bpm": 88.0},
    "dev02": {"label": "She Dreams in Blue", "bpm": 90.0},
    "dev03": {"label": "Catharsy - Drift", "bpm": 110.0},
    "dev04": {"label": "No means no", "bpm": 78.0},
}


def pct(estimate: float, reference: float) -> float:
    return 100 * (estimate - reference) / reference


def ratio_class(ratio: float) -> dict:
    """The nearest simple ratio and how far the actual ratio is from it."""
    name, value = min(RATIOS.items(), key=lambda kv: abs(ratio / kv[1] - 1))
    off = ratio / value - 1
    kind = ("near-exact" if abs(off) <= NEAR_EXACT
            else "approximate" if abs(off) <= MATCH else "none")
    return {"ratio": ratio, "nearest_simple_ratio": name,
            "deviation_pct": 100 * off, "class": kind}


def candidate_view(c: dict, lead_score: float, tapped: float) -> dict:
    return {
        "bpm": c["bpm"], "origin": c["origin"], "relation_to_main": c["relation"],
        "error_pct_vs_tapped": pct(c["bpm"], tapped),
        "acf": c["acf"], "support": c["support"], "preference": c["preference"],
        "score": c["score"], "score_share_of_leader": c["score"] / lead_score,
        "beat_tracking": {
            "tracked_bpm": c["tracked_bpm"],
            "tracked_error_pct_vs_tapped": None if c["tracked_bpm"] is None
            else pct(c["tracked_bpm"], tapped),
            "tracker_agrees": c["tracker_agrees"],
            "beat_coverage": c["beat_coverage"],
            "midpoint_ratio": c["midpoint_ratio"],
        },
    }


def compare(entry: dict, settings: dict) -> dict:
    rid = entry["recording_id"]
    tapped = TAPPED[rid]["bpm"]
    r = entry["result"]
    cands = r["candidates"]
    main = r["tempo_bpm"]
    peaks = [c for c in cands if c["origin"] == "peak"]
    lead = (next(c for c in cands if c["bpm"] == main) if main is not None
            else max(peaks, key=lambda c: c["score"]) if peaks else None)
    lead_score = lead["score"] if lead else float("nan")

    def nearest(bpm_target):
        if not cands:
            return None
        c = min(cands, key=lambda c: abs(c["bpm"] / bpm_target - 1))
        view = candidate_view(c, lead_score, tapped)
        view["error_pct_vs_target"] = pct(c["bpm"], bpm_target)
        view["within_match"] = abs(c["bpm"] / bpm_target - 1) <= MATCH
        view["offered"] = c["bpm"] == main or c["bpm"] in r["alternatives_bpm"]
        return view

    offered = ([main] if main is not None else []) + list(r["alternatives_bpm"])
    out = {
        "recording_id": rid,
        "title": f"{entry['artist']}, {entry['title']}",
        "tapped_bpm": tapped,
        "status": r["status"],
        "main_bpm": main,
        "alternatives_bpm": r["alternatives_bpm"],
        "reasons": r["reasons"],
        "strongest_acf": r["strongest_acf"],
        "no_tempo_threshold": settings["no_tempo_below"],
        "curve_peak_db": r["curve_peak_db"],
        "n_candidates": len(cands),
    }
    if main is not None:
        out["main"] = {
            "abs_error_bpm": abs(main - tapped),
            "signed_error_bpm": main - tapped,
            "error_pct": pct(main, tapped),
            "matches_tapped": abs(main / tapped - 1) <= MATCH,
            "relation": ratio_class(main / tapped),
            "beat_tracking": candidate_view(lead, lead_score, tapped)["beat_tracking"],
        }
        tracked = lead["tracked_bpm"]
        out["main"]["beat_tracking"]["relation"] = (
            None if tracked is None else ratio_class(tracked / tapped)
        )
    out["tapped_offered"] = any(abs(b / tapped - 1) <= MATCH for b in offered)
    out["nearest_candidate_to_tapped"] = nearest(tapped)
    out["nearest_candidate_to_double"] = nearest(2 * tapped)
    out["nearest_candidate_to_half"] = nearest(tapped / 2)
    return out


def fmt(v, d=2, sign=False):
    if v is None:
        return "—"
    return f"{v:+.{d}f}" if sign else f"{v:.{d}f}"


def markdown(rows: list[dict], record: dict) -> str:
    lines = [
        f"# Tempo comparison {VERSION}: blind estimates against tapped tempos",
        "",
        f"Made {record['made_utc']}. Estimates from `{ESTIMATES.relative_to(ROOT)}` "
        f"(SHA-256 `{ESTIMATES_SHA256[:12]}…`, verified unchanged), which was "
        "produced before the tapped tempos were revealed. The estimator was not "
        "run again.",
        "",
        "The tapped tempos are one listener's natural tempo for each excerpt: an "
        "independent human reference, not ground truth. No alternative tempo or "
        "uncertainty was recorded with them.",
        "",
        f"Tolerances, fixed before calculating: tempos match within {MATCH:.0%}; a "
        f"ratio is near-exact within {NEAR_EXACT:.0%} of a simple ratio, "
        f"approximate within {MATCH:.0%}.",
        "",
        "## Main estimate",
        "",
        "| Recording | Tapped | Status | Main | Error (BPM) | Error (%) | Main / tapped | Tapped offered? |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        m = row.get("main")
        rel = (f"{m['relation']['ratio']:.3f} (nearest {m['relation']['nearest_simple_ratio']}, "
               f"{m['relation']['deviation_pct']:+.2f}%, {m['relation']['class']})"
               if m else "—")
        lines.append(
            f"| {row['recording_id']} {row['title']} | {row['tapped_bpm']:g} | "
            f"{row['status']} | {fmt(row['main_bpm'])} | "
            f"{fmt(m and m['signed_error_bpm'], sign=True)} | "
            f"{fmt(m and m['error_pct'], sign=True)} | {rel} | "
            f"{'yes' if row['tapped_offered'] else 'no'} |"
        )
    lines += [
        "",
        "## Candidates nearest the tapped tempo, its double and its half",
        "",
        "Score share is the candidate's score divided by the main estimate's (or, "
        "with no tempo, the best peak's). Offered means main estimate or alternative.",
        "",
        "| Recording | Target | Nearest candidate | Off target (%) | Origin | Repetition (acf) | Score share | Offered? |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        for key, label in (("nearest_candidate_to_tapped", "tapped"),
                           ("nearest_candidate_to_double", "2 x tapped"),
                           ("nearest_candidate_to_half", "tapped / 2")):
            c = row[key]
            if c is None:
                continue
            lines.append(
                f"| {row['recording_id']} | {label} | {c['bpm']:.2f} | "
                f"{c['error_pct_vs_target']:+.2f}{'' if c['within_match'] else ' (outside 4%)'} | "
                f"{c['origin']} | {c['acf']:.3f} | {c['score_share_of_leader']:.0%} | "
                f"{'yes' if c['offered'] else 'no'} |"
            )
    lines += [
        "",
        "## Beat tracking (diagnostic only, not a reference)",
        "",
        "| Recording | Candidate | Tracked BPM | Tracked vs tapped (%) | Tracker agrees with candidate | Beat coverage |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        seen = set()
        for key in ("main", "nearest_candidate_to_tapped"):
            if key == "main" and "main" not in row:
                continue
            c = row["main"]["beat_tracking"] if key == "main" else row[key]["beat_tracking"]
            bpm = row["main_bpm"] if key == "main" else row[key]["bpm"]
            if bpm in seen:
                continue
            seen.add(bpm)
            lines.append(
                f"| {row['recording_id']} | {bpm:.2f}{' (main)' if key == 'main' else ''} | "
                f"{fmt(c['tracked_bpm'])} | {fmt(c['tracked_error_pct_vs_tapped'], sign=True)} | "
                f"{c['tracker_agrees']} | {fmt(c['beat_coverage'])} |"
            )
    s = record["summary"]
    lines += [
        "",
        "## Summary, kept separate",
        "",
        f"- **Estimator accuracy** (main estimate within {MATCH:.0%} of the tapped "
        f"tempo): {s['main_matches']} of {s['n']} ({', '.join(s['main_match_ids']) or 'none'}).",
        f"- **Tempo-level selection** (main estimate at about 2x or 1/2 the tapped "
        f"tempo): {', '.join(s['octave_ids']) or 'none'}. This is not counted as "
        "agreement.",
        f"- **Tapped tempo offered** (main or alternative): "
        f"{', '.join(s['offered_ids']) or 'none'}.",
        f"- **Tapped tempo listed anywhere among the candidates:** "
        f"{', '.join(s['listed_ids']) or 'none'}.",
        f"- **Ambiguity detection:** flagged ambiguous: "
        f"{', '.join(s['ambiguous_ids']) or 'none'}; marked clear but not matching "
        f"the tapped tempo: {', '.join(s['clear_mismatch_ids']) or 'none'}; no tempo: "
        f"{', '.join(s['no_tempo_ids']) or 'none'}.",
        "",
        "Four recordings, one listener. These figures describe these excerpts only.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    for path in (JSON_OUT, MD_OUT):
        if path.exists():
            raise SystemExit(f"{path} exists; not overwriting. Use a new VERSION.")
    digest = hashlib.sha256(ESTIMATES.read_bytes()).hexdigest()
    if digest != ESTIMATES_SHA256:
        raise SystemExit(f"{ESTIMATES} has changed (SHA-256 {digest}); stopping")
    estimates = json.loads(ESTIMATES.read_text())
    settings = estimates["configuration"]["tempo_settings"]
    rows = [compare(e, settings) for e in estimates["recordings"]]

    def ids(test):
        return [r["recording_id"] for r in rows if test(r)]

    summary = {
        "n": len(rows),
        "main_matches": len(ids(lambda r: r.get("main", {}).get("matches_tapped"))),
        "main_match_ids": ids(lambda r: r.get("main", {}).get("matches_tapped")),
        "octave_ids": ids(lambda r: "main" in r
                          and r["main"]["relation"]["nearest_simple_ratio"] in ("2", "1/2")
                          and r["main"]["relation"]["class"] != "none"),
        "offered_ids": ids(lambda r: r["tapped_offered"]),
        "listed_ids": ids(lambda r: r["nearest_candidate_to_tapped"] is not None
                          and r["nearest_candidate_to_tapped"]["within_match"]),
        "ambiguous_ids": ids(lambda r: r["status"] == "ambiguous"),
        "clear_mismatch_ids": ids(lambda r: r["status"] == "clear"
                                  and not r["main"]["matches_tapped"]),
        "no_tempo_ids": ids(lambda r: r["status"] == "no_tempo"),
    }
    record = {
        "description": "Comparison of the frozen blind tempo estimates with the "
        "researcher's tapped tempos. The tapped tempos are a human reference, "
        "not ground truth.",
        "version": VERSION,
        "made_utc": datetime.now(timezone.utc).isoformat(),
        "estimates_file": str(ESTIMATES.relative_to(ROOT)),
        "estimates_sha256": digest,
        "tapped": TAPPED,
        "tapped_note": "One natural tempo per excerpt from one listener; no "
        "alternative or uncertainty was recorded.",
        "tolerances": {"match": MATCH, "near_exact_ratio": NEAR_EXACT},
        "comparisons": rows,
        "summary": summary,
    }
    JSON_OUT.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    MD_OUT.write_text(markdown(rows, record))
    for path in (JSON_OUT, MD_OUT):
        path.chmod(0o444)
    print(MD_OUT.read_text())
    if hashlib.sha256(ESTIMATES.read_bytes()).hexdigest() != ESTIMATES_SHA256:
        sys.exit("WARNING: the estimates file changed during the comparison")


if __name__ == "__main__":
    main()
