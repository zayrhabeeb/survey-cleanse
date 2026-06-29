#!/usr/bin/env python3
"""
apply_weights.py — Compute survey-weighted statistics and run WLS regression.

Usage:
    python apply_weights.py INPUT.csv --weight WEIGHT_COL --outcome OUTCOME_COL
                            [--predictors VAR1 VAR2 ...]
                            [--group GROUP_COL]
                            [--mode mean|proportion|regression]

Modes:
    mean         Weighted mean of OUTCOME (plus unweighted mean for comparison).
                 Use --group to stratify by a categorical variable.
    proportion   Weighted value proportions for a categorical OUTCOME.
                 Use --group to show proportions within subgroups.
    regression   WLS regression of OUTCOME on PREDICTORS using WEIGHT_COL
                 as the observation weight. Requires statsmodels.

Weight type guidance
--------------------
sampling_weights (design / probability weights)
    Assigned by the survey organisation; equal to the inverse of selection
    probability. Use for population-representative descriptive statistics.

post_stratification / raking weights
    Calibrate sample demographic margins to external benchmarks (Census, etc.).
    Use when you need the sample to represent the target population but the raw
    sample demographics diverge from benchmarks.

no weights
    Appropriate for purely within-sample causal inference (e.g., an experiment
    with no attrition), or when the research question is about model parameters
    that are constant across the population. Weighting can inflate variance
    without correcting bias when the selection mechanism is ignorable.

complex survey (stratified + clustered designs)
    Use the statsmodels SurveyLS module or R's survey package for correct
    variance estimation; simple WLS does not account for clustering.

Dependencies: pandas, numpy, statsmodels (regression mode only)
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import statsmodels.api as sm

    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False


# ── Core statistics ────────────────────────────────────────────────────────────

def weighted_mean(series: pd.Series, weights: pd.Series) -> float:
    mask = series.notna() & weights.notna() & (weights > 0)
    if mask.sum() == 0:
        return float("nan")
    return float(np.average(series[mask], weights=weights[mask]))


def weighted_proportion(series: pd.Series, weights: pd.Series) -> pd.Series:
    mask = series.notna() & weights.notna() & (weights > 0)
    w_total = weights[mask].sum()
    if w_total == 0:
        return pd.Series(dtype=float)
    result = {}
    for val in sorted(series[mask].unique()):
        result[val] = float(weights[mask & (series == val)].sum() / w_total)
    return pd.Series(result)


def run_wls(
    outcome: pd.Series,
    predictors: pd.DataFrame,
    weights: pd.Series,
):
    if not HAS_STATSMODELS:
        raise ImportError(
            "statsmodels is required for regression mode.\n"
            "Install with:  pip install statsmodels"
        )
    mask = outcome.notna() & weights.notna() & (weights > 0) & predictors.notna().all(axis=1)
    n = mask.sum()
    if n == 0:
        raise ValueError("No complete observations after dropping NaN.")
    y = outcome[mask]
    X = sm.add_constant(predictors[mask].astype(float))
    w = weights[mask]
    return sm.WLS(y, X, weights=w).fit()


# ── CLI ────────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input", help="Input CSV file")
    parser.add_argument("--weight", required=True, help="Survey weight column name")
    parser.add_argument("--outcome", required=True, help="Outcome variable column name")
    parser.add_argument("--predictors", nargs="+", help="Predictor column(s) for regression")
    parser.add_argument("--group", help="Grouping variable for stratified output")
    parser.add_argument(
        "--mode",
        choices=["mean", "proportion", "regression"],
        default="mean",
        help="Analysis mode (default: mean)",
    )
    args = parser.parse_args()

    df = pd.read_csv(args.input)

    required = [args.weight, args.outcome]
    if args.predictors:
        required.extend(args.predictors)
    if args.group:
        required.append(args.group)

    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"ERROR: Column(s) not found in data: {missing}", file=sys.stderr)
        print(f"Available columns: {list(df.columns)}", file=sys.stderr)
        return 1

    weights = pd.to_numeric(df[args.weight], errors="coerce")
    outcome = pd.to_numeric(df[args.outcome], errors="coerce") if args.mode != "proportion" else df[args.outcome]

    # ── mean ──────────────────────────────────────────────────────────────────
    if args.mode == "mean":
        groups = df[args.group].unique() if args.group else [None]
        print(f"Weighted mean of '{args.outcome}'")
        print(f"{'Group':<20}  {'Weighted':>10}  {'Unweighted':>12}  {'N':>6}")
        print("-" * 55)
        for grp in sorted(groups, key=lambda x: (x is None, x)):
            if grp is not None:
                mask = df[args.group] == grp
            else:
                mask = pd.Series([True] * len(df), index=df.index)
            y = outcome[mask]
            w = weights[mask]
            wm = weighted_mean(y, w)
            um = float(y.mean())
            n = int(y.notna().sum())
            label = f"{args.group}={grp}" if grp is not None else "Overall"
            print(f"  {label:<18}  {wm:>10.4f}  {um:>12.4f}  {n:>6}")

    # ── proportion ────────────────────────────────────────────────────────────
    elif args.mode == "proportion":
        groups = df[args.group].unique() if args.group else [None]
        for grp in sorted(groups, key=lambda x: (x is None, x)):
            if grp is not None:
                mask = df[args.group] == grp
                header = f"Weighted proportions of '{args.outcome}'  [{args.group}={grp}]"
            else:
                mask = pd.Series([True] * len(df), index=df.index)
                header = f"Weighted proportions of '{args.outcome}'"
            props = weighted_proportion(df[args.outcome][mask], weights[mask])
            print(f"\n{header}")
            print(f"  {'Value':<20}  {'Weighted %':>10}  {'Unweighted %':>13}")
            print("  " + "-" * 48)
            vc = df[args.outcome][mask].value_counts(normalize=True)
            for val, wprop in props.items():
                uprop = vc.get(val, 0.0)
                print(f"  {str(val):<20}  {wprop * 100:>9.1f}%  {uprop * 100:>12.1f}%")

    # ── regression ────────────────────────────────────────────────────────────
    elif args.mode == "regression":
        if not args.predictors:
            print("ERROR: --predictors required for regression mode.", file=sys.stderr)
            return 1
        predictors = df[args.predictors].apply(pd.to_numeric, errors="coerce")
        try:
            result = run_wls(outcome, predictors, weights)
        except (ImportError, ValueError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(result.summary())

    return 0


if __name__ == "__main__":
    sys.exit(main())
