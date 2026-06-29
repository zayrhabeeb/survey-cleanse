#!/usr/bin/env python3
"""
generate_codebook.py — Auto-generate a variable codebook from a CSV survey file.

Usage:
    python generate_codebook.py INPUT.csv
                                [--labels LABELS.json]
                                [--output OUTPUT.md]
                                [--format md|html]
                                [--max-cats N]

Arguments:
    INPUT.csv        Raw (or cleaned) survey CSV.
    --labels FILE    JSON label/value dictionary. Format:
                         {
                           "var_name": {
                             "label": "Human-readable variable name",
                             "values": { "1": "Male", "2": "Female" }
                           }
                         }
                     Variables not listed in the file are still included in the
                     codebook; they just display the column name as label.
    --output FILE    Output path (default: INPUT_codebook.md or .html).
    --format         md  → Markdown (default, renders on GitHub)
                     html → standalone HTML with minimal CSS
    --max-cats N     Show per-value frequency tables only for variables with ≤ N
                     unique values. Default: 20.

Workflow tip: run recode_missing.py first so that % missing reflects true
missingness rather than sentinel contamination.

Dependencies: pandas, numpy
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


# ── Per-variable statistics ────────────────────────────────────────────────────

def compute_stats(series: pd.Series, is_numeric: bool) -> dict:
    n_total = len(series)
    n_missing = int(series.isna().sum())
    n_valid = n_total - n_missing
    stats = {
        "n_total": n_total,
        "n_missing": n_missing,
        "pct_missing": round(100.0 * n_missing / n_total, 1) if n_total else 0.0,
        "n_valid": n_valid,
    }
    if is_numeric and n_valid > 0:
        valid = series.dropna()
        stats.update({
            "min": round(float(valid.min()), 4),
            "max": round(float(valid.max()), 4),
            "mean": round(float(valid.mean()), 4),
            "median": round(float(valid.median()), 4),
            "std": round(float(valid.std()), 4),
        })
    elif not is_numeric and n_valid > 0:
        stats["n_unique"] = int(series.dropna().nunique())
    return stats


# ── Markdown renderer ──────────────────────────────────────────────────────────

def render_markdown(df: pd.DataFrame, labels: dict, max_cats: int) -> str:
    lines = [
        "# Survey Codebook",
        "",
        f"| | |",
        f"|---|---|",
        f"| **Observations** | {len(df):,} |",
        f"| **Variables** | {len(df.columns)} |",
        "",
        "---",
        "",
    ]

    for col in df.columns:
        is_numeric = pd.api.types.is_numeric_dtype(df[col])
        meta = labels.get(col, {})
        var_label = meta.get("label", "")
        val_labels: dict = meta.get("values", {})
        stats = compute_stats(df[col], is_numeric)

        lines.append(f"## `{col}`")
        if var_label:
            lines.append(f"**Label:** {var_label}  ")
        dtype_label = "Numeric" if is_numeric else "Categorical / String"
        lines.append(f"**Type:** {dtype_label}  ")
        lines.append(
            f"**Missing:** {stats['n_missing']:,} / {stats['n_total']:,} "
            f"({stats['pct_missing']}%)  "
        )
        lines.append(f"**Valid obs:** {stats['n_valid']:,}  ")

        if is_numeric and "mean" in stats:
            lines.append(
                f"**Range:** [{stats['min']}, {stats['max']}]  "
                f"**Mean:** {stats['mean']}  "
                f"**Median:** {stats['median']}  "
                f"**SD:** {stats['std']}  "
            )
        elif not is_numeric:
            lines.append(f"**Unique values:** {stats.get('n_unique', 0):,}  ")

        valid = df[col].dropna()
        if len(valid) > 0 and valid.nunique() <= max_cats:
            vc = valid.value_counts().sort_index()
            lines += ["", "| Value | Label | N | % |", "|-------|-------|--:|--:|"]
            for val, count in vc.items():
                key = str(val)
                # Try integer key first (e.g. "1" before "1.0")
                int_key = str(int(val)) if isinstance(val, float) and val == int(val) else key
                lbl = val_labels.get(int_key, val_labels.get(key, ""))
                pct = 100.0 * count / stats["n_valid"] if stats["n_valid"] else 0
                lines.append(f"| `{val}` | {lbl} | {count} | {pct:.1f}% |")
        elif len(valid) > 0:
            lines.append(
                f"\n*(Not listing individual values — "
                f"{valid.nunique():,} unique values present)*  "
            )

        lines += ["", "---", ""]

    return "\n".join(lines)


# ── HTML renderer ──────────────────────────────────────────────────────────────

def render_html(df: pd.DataFrame, labels: dict, max_cats: int) -> str:
    css = (
        "body{font-family:system-ui,sans-serif;max-width:960px;margin:2em auto;padding:0 1em;color:#222}"
        "h1{border-bottom:3px solid #4a6fa5;padding-bottom:.3em}"
        "h2{color:#4a6fa5;margin-top:2em;border-bottom:1px solid #ccc}"
        "table{border-collapse:collapse;width:100%;margin:.8em 0}"
        "th,td{border:1px solid #ddd;padding:6px 10px;text-align:left}"
        "th{background:#f5f7fb}"
        "code{background:#f0f0f0;padding:1px 4px;border-radius:3px;font-size:.9em}"
        "p.meta{color:#555;font-size:.9em}"
        "hr{border:none;border-top:1px solid #eee;margin:2em 0}"
    )
    rows = [
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>",
        f"<title>Survey Codebook</title><style>{css}</style></head><body>",
        "<h1>Survey Codebook</h1>",
        f"<p class='meta'><b>Observations:</b> {len(df):,} &nbsp;|&nbsp; "
        f"<b>Variables:</b> {len(df.columns)}</p>",
    ]

    for col in df.columns:
        is_numeric = pd.api.types.is_numeric_dtype(df[col])
        meta = labels.get(col, {})
        var_label = meta.get("label", "")
        val_labels: dict = meta.get("values", {})
        stats = compute_stats(df[col], is_numeric)

        rows.append(f"<h2><code>{col}</code></h2>")
        if var_label:
            rows.append(f"<p><b>Label:</b> {var_label}</p>")
        dtype_label = "Numeric" if is_numeric else "Categorical / String"
        rows.append(
            f"<p class='meta'>"
            f"<b>Type:</b> {dtype_label} &nbsp;|&nbsp; "
            f"<b>Missing:</b> {stats['n_missing']:,} / {stats['n_total']:,} ({stats['pct_missing']}%) "
            f"&nbsp;|&nbsp; <b>Valid:</b> {stats['n_valid']:,}"
            f"</p>"
        )
        if is_numeric and "mean" in stats:
            rows.append(
                f"<p class='meta'>"
                f"<b>Range:</b> [{stats['min']}, {stats['max']}] &nbsp;|&nbsp; "
                f"<b>Mean:</b> {stats['mean']} &nbsp;|&nbsp; "
                f"<b>Median:</b> {stats['median']} &nbsp;|&nbsp; "
                f"<b>SD:</b> {stats['std']}"
                f"</p>"
            )

        valid = df[col].dropna()
        if len(valid) > 0 and valid.nunique() <= max_cats:
            vc = valid.value_counts().sort_index()
            rows.append("<table><tr><th>Value</th><th>Label</th><th>N</th><th>%</th></tr>")
            for val, count in vc.items():
                key = str(val)
                int_key = str(int(val)) if isinstance(val, float) and val == int(val) else key
                lbl = val_labels.get(int_key, val_labels.get(key, ""))
                pct = 100.0 * count / stats["n_valid"] if stats["n_valid"] else 0
                rows.append(
                    f"<tr><td><code>{val}</code></td><td>{lbl}</td>"
                    f"<td>{count}</td><td>{pct:.1f}%</td></tr>"
                )
            rows.append("</table>")
        elif len(valid) > 0:
            rows.append(f"<p><em>{valid.nunique():,} unique values — not listing individually.</em></p>")

        rows.append("<hr>")

    rows.append("</body></html>")
    return "\n".join(rows)


# ── CLI ────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Input CSV file")
    parser.add_argument("--labels", help="JSON label/value dictionary path")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--format", choices=["md", "html"], default="md", dest="fmt")
    parser.add_argument("--max-cats", type=int, default=20, metavar="N")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: File not found: {input_path}", file=sys.stderr)
        return 1

    ext = ".html" if args.fmt == "html" else ".md"
    default_stem = input_path.stem + "_codebook"
    output_path = Path(args.output) if args.output else input_path.with_stem(default_stem).with_suffix(ext)

    df = pd.read_csv(input_path)
    labels: dict = {}
    if args.labels:
        with open(args.labels, encoding="utf-8") as fh:
            labels = json.load(fh)

    print(
        f"Generating {args.fmt.upper()} codebook for {input_path.name}: "
        f"{len(df):,} rows, {len(df.columns)} columns"
    )

    content = render_html(df, labels, args.max_cats) if args.fmt == "html" else render_markdown(df, labels, args.max_cats)

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(content)
    print(f"Codebook written to: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
