#!/usr/bin/env python3
"""
panel_checks.py — Audit common data quality issues in panel / longitudinal survey data.

Usage:
    python panel_checks.py INPUT.csv --id ID_COL --wave WAVE_COL
                           [--time-invariant VAR1 VAR2 ...]
                           [--output REPORT.md]

Arguments:
    INPUT.csv               Panel CSV in long format (one row per unit × wave).
    --id COL                Unit identifier column (person / household / firm ID).
    --wave COL              Time / wave indicator column.
    --time-invariant COLS   Columns that should be constant within a unit over time
                            (e.g., birth_year, country_of_birth, gender_at_birth).
    --output FILE           Markdown report path (default: INPUT_panel_report.md).

Checks performed:
    1. Duplicate observations  — same (ID, wave) pair appears more than once.
       Typical cause: merge artifact or double-entry error.

    2. Unbalanced panel — units with fewer observed waves than the maximum.
       The report lists affected unit IDs and the distribution of wave counts.

    3. Attrition — of units present in the *first* wave, how many are missing
       in each subsequent wave?  Reports N retained, N lost, and % lost per wave.

    4. Time-invariant consistency — variables expected to be constant within a
       unit show within-unit variation across waves.  Reports offending unit IDs
       and the conflicting values observed.

Dependencies: pandas, numpy
"""

import argparse
import sys
from pathlib import Path

import pandas as pd


# ── Individual checks ──────────────────────────────────────────────────────────

def check_duplicates(df: pd.DataFrame, id_col: str, wave_col: str) -> dict:
    dupes = df.duplicated(subset=[id_col, wave_col], keep=False)
    dup_ids = df.loc[dupes, id_col].unique().tolist()
    return {
        "n_duplicate_rows": int(dupes.sum()),
        "n_affected_units": len(dup_ids),
        "affected_unit_ids": dup_ids[:25],
    }


def check_balance(df: pd.DataFrame, id_col: str, wave_col: str) -> dict:
    wave_counts = df.groupby(id_col)[wave_col].nunique()
    all_waves = sorted(df[wave_col].unique())
    max_waves = int(wave_counts.max())
    unbalanced = wave_counts[wave_counts < max_waves]
    return {
        "total_units": int(wave_counts.shape[0]),
        "all_waves": all_waves,
        "max_waves_observed": max_waves,
        "n_unbalanced_units": int(unbalanced.shape[0]),
        "unbalanced_unit_ids": unbalanced.index.tolist()[:25],
        "wave_count_distribution": {
            int(k): int(v) for k, v in wave_counts.value_counts().sort_index().items()
        },
    }


def check_attrition(df: pd.DataFrame, id_col: str, wave_col: str) -> dict:
    all_waves = sorted(df[wave_col].unique())
    if len(all_waves) < 2:
        return {"note": "Only one wave detected — attrition analysis requires ≥ 2 waves."}

    first_wave = all_waves[0]
    baseline_ids = set(df.loc[df[wave_col] == first_wave, id_col].unique())
    result: dict = {}

    for wave in all_waves[1:]:
        wave_ids = set(df.loc[df[wave_col] == wave, id_col].unique())
        retained = baseline_ids & wave_ids
        lost = baseline_ids - wave_ids
        new_entrants = wave_ids - baseline_ids
        result[str(wave)] = {
            "n_baseline": len(baseline_ids),
            "n_retained": len(retained),
            "n_lost": len(lost),
            "pct_lost": round(100.0 * len(lost) / len(baseline_ids), 1) if baseline_ids else 0.0,
            "n_new_entrants": len(new_entrants),
            "lost_ids_sample": sorted(list(lost))[:10],
        }

    return result


def check_time_invariant(df: pd.DataFrame, id_col: str, cols: list) -> dict:
    result: dict = {}
    for col in cols:
        if col not in df.columns:
            result[col] = {"error": "Column not found in data."}
            continue
        inconsistent = df.groupby(id_col)[col].nunique().pipe(lambda s: s[s > 1])
        if len(inconsistent) == 0:
            result[col] = {"n_inconsistent_units": 0}
        else:
            examples: dict = {}
            for uid in inconsistent.index[:8]:
                vals = df.loc[df[id_col] == uid, col].dropna().unique().tolist()
                examples[str(uid)] = vals
            result[col] = {
                "n_inconsistent_units": int(len(inconsistent)),
                "affected_unit_ids": inconsistent.index.tolist()[:25],
                "examples": examples,
            }
    return result


# ── Markdown report ────────────────────────────────────────────────────────────

def render_report(
    checks: dict,
    id_col: str,
    wave_col: str,
    input_name: str,
    ti_cols: list,
) -> str:
    lines = [
        "# Panel Data Quality Report",
        "",
        f"| | |",
        f"|---|---|",
        f"| **File** | {input_name} |",
        f"| **ID column** | `{id_col}` |",
        f"| **Wave column** | `{wave_col}` |",
        f"| **Time-invariant variables checked** | {', '.join(f'`{c}`' for c in ti_cols) if ti_cols else '*(none specified)*'} |",
        "",
        "---",
        "",
    ]

    # 1. Duplicates
    d = checks["duplicates"]
    status = "[!] Issues found" if d["n_duplicate_rows"] > 0 else "[ok] Clean"
    lines += [
        f"## 1. Duplicate Observations — {status}",
        "",
    ]
    if d["n_duplicate_rows"] == 0:
        lines.append("No duplicate `(ID, wave)` pairs detected.")
    else:
        lines.append(
            f"**{d['n_duplicate_rows']} duplicate rows** across "
            f"**{d['n_affected_units']} unit(s)**."
        )
        lines.append(f"Affected unit IDs (up to 25): `{d['affected_unit_ids']}`")
    lines += ["", "---", ""]

    # 2. Balance
    b = checks["balance"]
    status = "[!] Unbalanced" if b["n_unbalanced_units"] > 0 else "[ok] Balanced"
    lines += [
        f"## 2. Panel Balance — {status}",
        "",
        f"| Statistic | Value |",
        f"|-----------|-------|",
        f"| Total units | {b['total_units']:,} |",
        f"| Waves observed | {b['all_waves']} |",
        f"| Maximum waves per unit | {b['max_waves_observed']} |",
        f"| Unbalanced units | {b['n_unbalanced_units']:,} |",
        "",
    ]
    if b["n_unbalanced_units"] > 0:
        lines.append(f"Unbalanced unit IDs (up to 25): `{b['unbalanced_unit_ids']}`")
        lines.append("")
    wd = b["wave_count_distribution"]
    if wd:
        lines += ["**Wave count distribution:**", "", "| Waves observed | Units |", "|---:|---:|"]
        for waves, count in sorted(wd.items()):
            lines.append(f"| {waves} | {count} |")
    lines += ["", "---", ""]

    # 3. Attrition
    a = checks["attrition"]
    if "note" in a:
        lines += [f"## 3. Attrition Analysis", "", a["note"], "", "---", ""]
    else:
        has_attrition = any(v["n_lost"] > 0 for v in a.values())
        status = "[!] Attrition detected" if has_attrition else "[ok] No attrition"
        lines += [
            f"## 3. Attrition Analysis — {status}",
            "",
            "*(Baseline = units observed in the first wave)*",
            "",
            "| Wave | Baseline N | Retained | Lost | % Lost | New Entrants |",
            "|------|----------:|--------:|-----:|------:|-------------:|",
        ]
        for wave, info in a.items():
            lines.append(
                f"| {wave} | {info['n_baseline']} | {info['n_retained']} | "
                f"{info['n_lost']} | {info['pct_lost']}% | {info['n_new_entrants']} |"
            )
        # List lost IDs for the last wave
        last = list(a.values())[-1]
        if last["lost_ids_sample"]:
            lines.append(f"\nUnits lost by final wave (sample): `{last['lost_ids_sample']}`")
    lines += ["", "---", ""]

    # 4. Time-invariant
    ti = checks["time_invariant"]
    if not ti:
        lines += [
            "## 4. Time-Invariant Variable Consistency",
            "",
            "No time-invariant variables were specified (`--time-invariant`).",
            "",
            "---",
            "",
        ]
    else:
        any_issues = any(
            isinstance(v, dict) and v.get("n_inconsistent_units", 0) > 0
            for v in ti.values()
        )
        status = "[!] Inconsistencies found" if any_issues else "[ok] All consistent"
        lines += [f"## 4. Time-Invariant Variable Consistency — {status}", ""]
        for col, info in ti.items():
            if "error" in info:
                lines.append(f"**`{col}`**: {info['error']}")
            elif info["n_inconsistent_units"] == 0:
                lines.append(f"**`{col}`**: [ok] consistent across all units")
            else:
                lines.append(
                    f"**`{col}`** — **{info['n_inconsistent_units']} unit(s)** "
                    f"have inconsistent values:"
                )
                lines += ["", "| Unit ID | Values observed |", "|---------|----------------|"]
                for uid, vals in info.get("examples", {}).items():
                    lines.append(f"| `{uid}` | {vals} |")
                lines.append("")
    lines += ["", "---", ""]

    return "\n".join(lines)


# ── CLI ────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Input panel CSV (long format)")
    parser.add_argument("--id", required=True, dest="id_col", help="Unit identifier column")
    parser.add_argument("--wave", required=True, dest="wave_col", help="Wave/time column")
    parser.add_argument("--time-invariant", nargs="+", default=[], metavar="COL",
                        help="Columns expected constant within each unit")
    parser.add_argument("--output", help="Output Markdown report path")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: File not found: {input_path}", file=sys.stderr)
        return 1

    output_path = (
        Path(args.output)
        if args.output
        else input_path.with_stem(input_path.stem + "_panel_report").with_suffix(".md")
    )

    df = pd.read_csv(input_path)
    missing_cols = [c for c in [args.id_col, args.wave_col] if c not in df.columns]
    if missing_cols:
        print(f"ERROR: Required column(s) not found in data: {missing_cols}", file=sys.stderr)
        print(f"Available columns: {list(df.columns)}", file=sys.stderr)
        return 1

    n_units = df[args.id_col].nunique()
    n_waves = df[args.wave_col].nunique()
    print(
        f"Running panel checks on {input_path.name}: "
        f"{len(df):,} rows · {n_units} units · {n_waves} waves"
    )

    checks = {
        "duplicates": check_duplicates(df, args.id_col, args.wave_col),
        "balance": check_balance(df, args.id_col, args.wave_col),
        "attrition": check_attrition(df, args.id_col, args.wave_col),
        "time_invariant": check_time_invariant(df, args.id_col, args.time_invariant),
    }

    # Stdout summary
    d, b, a, ti = checks["duplicates"], checks["balance"], checks["attrition"], checks["time_invariant"]
    print("\n-- Summary --------------------------------------------------")
    print(f"  Duplicates       : {d['n_duplicate_rows']} duplicate rows  ({d['n_affected_units']} units affected)")
    print(f"  Balance          : {b['n_unbalanced_units']} / {b['total_units']} units unbalanced")

    if "note" not in a and a:
        last_wave = list(a.keys())[-1]
        info = a[last_wave]
        print(f"  Attrition        : {info['n_lost']} units lost by wave {last_wave} ({info['pct_lost']}% of baseline)")

    n_ti_issues = sum(
        1 for v in ti.values()
        if isinstance(v, dict) and v.get("n_inconsistent_units", 0) > 0
    )
    print(f"  Time-invariant   : {n_ti_issues} / {len(ti)} checked variables have inconsistencies")

    report = render_report(checks, args.id_col, args.wave_col, input_path.name, args.time_invariant)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(f"\nFull report written to: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
