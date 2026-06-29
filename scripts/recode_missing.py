#!/usr/bin/env python3
"""
recode_missing.py -- Recode survey sentinel/missing-value codes to NaN.

Usage:
    python recode_missing.py INPUT.csv [OUTPUT.csv]
                             [--sentinels '[-97, "idk"]']
                             [--codebook-sentinels VAR_SENTINELS.json]

Arguments:
    INPUT.csv                    Path to input CSV file.
    OUTPUT.csv                   Output path (default: INPUT_cleaned.csv).
    --sentinels JSON_LIST        Extra global sentinels as a JSON list.
                                 Example: '[−97, "skip", "n.a."]'
    --codebook-sentinels FILE    JSON mapping variable names to their sentinel
                                 lists: {"income": [−99, 999], "vote": [−9, −8]}.
                                 Useful when different variables use different codes.

Default sentinels recoded to NaN (no config required):
    Numeric : −99, −98, −97, −9, 998, 999, 9998, 9999
    String  : "", " ", ".", "N/A", "NA", "n/a", "na", "N/a",
              "Don't know", "Don't Know", "DONT KNOW", "dont know",
              "Refused", "refused", "REFUSED",
              "dk", "DK", "Dk", "rf", "RF", "Rf",
              "Missing", "MISSING", "missing",
              "No response", "NO RESPONSE", "No Response",
              "Not applicable", "NOT APPLICABLE", "Not Applicable",
              "Inapplicable", "INAPPLICABLE",
              "Skipped", "SKIPPED"

Survey conventions reference: see references/conventions.md
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_NUMERIC_SENTINELS = frozenset({-99, -98, -97, -9, 998, 999, 9998, 9999})

DEFAULT_STRING_SENTINELS = frozenset({
    "", " ", ".", "N/A", "NA", "n/a", "na", "N/a",
    "Don't know", "Don't Know", "DONT KNOW", "dont know",
    "Refused", "refused", "REFUSED",
    "dk", "DK", "Dk", "rf", "RF", "Rf",
    "Missing", "MISSING", "missing",
    "No response", "NO RESPONSE", "No Response",
    "Not applicable", "NOT APPLICABLE", "Not Applicable",
    "Inapplicable", "INAPPLICABLE",
    "Skipped", "SKIPPED",
})


def recode_missing(
    df: pd.DataFrame,
    extra_numeric: set = None,
    extra_string: set = None,
    variable_sentinels: dict = None,
) -> tuple:
    """
    Recode sentinel/missing-value codes in df to NaN.

    Parameters
    ----------
    df : pd.DataFrame
        Input data frame (will not be modified in place).
    extra_numeric : set, optional
        Additional numeric sentinels merged with defaults.
    extra_string : set, optional
        Additional string sentinels merged with defaults.
    variable_sentinels : dict, optional
        Per-variable overrides: {col_name: [sentinel_values]}.
        These are *added* to the global set for that column, not substituted.

    Returns
    -------
    cleaned_df : pd.DataFrame
    report : dict
        Mapping col_name -> {"n_recoded": int, "values_found": [str, ...]}
    """
    num_sent = set(DEFAULT_NUMERIC_SENTINELS)
    str_sent = set(DEFAULT_STRING_SENTINELS)
    if extra_numeric:
        num_sent.update(extra_numeric)
    if extra_string:
        str_sent.update(extra_string)

    df = df.copy()
    report: dict = {}

    for col in df.columns:
        col_sentinels: set = set()

        if variable_sentinels and col in variable_sentinels:
            col_sentinels.update(variable_sentinels[col])

        if pd.api.types.is_numeric_dtype(df[col]):
            col_sentinels.update(num_sent)
        else:
            col_sentinels.update(str_sent)
            # Mixed-type object columns may store numeric sentinels as strings
            for ns in num_sent:
                col_sentinels.add(str(int(ns)) if float(ns) == int(ns) else str(ns))
                col_sentinels.add(str(float(ns)))

        mask = df[col].isin(col_sentinels)
        n_recoded = int(mask.sum())
        if n_recoded > 0:
            report[col] = {
                "n_recoded": n_recoded,
                "values_found": sorted({str(v) for v in df.loc[mask, col].unique()}),
            }
            df.loc[mask, col] = np.nan

    return df, report


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Input CSV file path")
    parser.add_argument("output", nargs="?", help="Output CSV path (default: INPUT_cleaned.csv)")
    parser.add_argument(
        "--sentinels",
        default=None,
        help='Extra global sentinels as JSON list, e.g. \'[-97, "idk"]\'',
    )
    parser.add_argument(
        "--codebook-sentinels",
        default=None,
        metavar="FILE",
        help="JSON file mapping variable names to lists of their sentinel values",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: File not found: {input_path}", file=sys.stderr)
        return 1

    output_path = (
        Path(args.output)
        if args.output
        else input_path.with_stem(input_path.stem + "_cleaned")
    )

    extra_numeric: set = set()
    extra_string: set = set()
    if args.sentinels:
        try:
            items = json.loads(args.sentinels)
        except json.JSONDecodeError as exc:
            print(f"ERROR: --sentinels must be valid JSON: {exc}", file=sys.stderr)
            return 1
        for item in items:
            if isinstance(item, (int, float)):
                extra_numeric.add(item)
            else:
                extra_string.add(str(item))

    variable_sentinels = None
    if args.codebook_sentinels:
        with open(args.codebook_sentinels, encoding="utf-8") as fh:
            variable_sentinels = json.load(fh)

    print(f"Reading {input_path} ...")
    # Read as strings first so no sentinel codes are silently lost during type inference
    df = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    # Promote columns to numeric where every value in the column is numeric.
    # pd.to_numeric errors="ignore" was removed in pandas 3; replicate manually.
    def _try_numeric(col: pd.Series) -> pd.Series:
        try:
            return pd.to_numeric(col, errors="raise")
        except (ValueError, TypeError):
            return col
    df = df.apply(_try_numeric)
    print(f"Shape: {df.shape[0]:,} rows × {df.shape[1]} columns")

    cleaned, report = recode_missing(df, extra_numeric, extra_string, variable_sentinels)

    cleaned.to_csv(output_path, index=False)
    print(f"\nCleaned data written to: {output_path}")

    if report:
        print("\n-- Recoding Report ------------------------------------------")
        max_col = max(len(c) for c in report)
        for col, info in report.items():
            vals = ", ".join(info["values_found"])
            print(f"  {col:<{max_col}}  {info['n_recoded']:>4} cells  ({vals} -> NaN)")
        total = sum(v["n_recoded"] for v in report.values())
        print(f"\n  Total cells recoded: {total}")
    else:
        print("\nNo sentinel values found -- data unchanged.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
