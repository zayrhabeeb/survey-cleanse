---
name: survey-cleanse
description: >
  Use this skill for any survey, panel, or longitudinal dataset cleaning task.
  Triggers include: recoding missing-value sentinel codes (-99, 998, "Don't
  know", "Refused", etc.) into NaN; generating a codebook or data dictionary
  from a CSV with variable labels, types, and missing-data stats; applying
  survey weights for weighted means, proportions, or WLS regression; and panel
  integrity checks like duplicate IDs, unbalanced panels, attrition, and
  inconsistent time-invariant variables (e.g. birth year changing across
  waves). Use immediately whenever the user mentions survey data, panel or
  longitudinal data, GSS/ANES/CPS/LSMS/DHS/Eurobarometer datasets, sentinel or
  missing-value codes, codebooks, survey weights, sampling or
  post-stratification weights, or panel attrition — even without explicit
  instructions to do so.
---

# survey-cleanse

A toolkit for economists and data scientists who work with messy survey and panel data.
Four standalone Python scripts cover the most common data-cleaning tasks. All scripts
write their output to disk and print a human-readable summary to stdout.

---

## Quick Reference

| Task | Script | Key flags |
|------|--------|-----------|
| Recode sentinel/missing codes → NaN | `scripts/recode_missing.py` | `--sentinels`, `--codebook-sentinels` |
| Weighted means / proportions / WLS | `scripts/apply_weights.py` | `--weight`, `--outcome`, `--mode` |
| Auto-generate Markdown/HTML codebook | `scripts/generate_codebook.py` | `--labels`, `--format`, `--max-cats` |
| Panel integrity checks | `scripts/panel_checks.py` | `--id`, `--wave`, `--time-invariant` |

---

## 1. Recoding Missing-Value Sentinel Codes

**When to use:** The dataset uses numeric or string codes to represent "missing",
"don't know", "refused", or "not applicable" instead of actual NaN/null values.
This corrupts means, regressions, and frequency tables.

**Default sentinels recoded to NaN — no configuration needed:**
- Numeric: `-99, -98, -97, -9, 998, 999, 9998, 9999`
- Strings: `""`, `"."`, `"N/A"`, `"NA"`, `"Don't know"`, `"Refused"`, `"DK"`, `"RF"`,
  `"Missing"`, `"No response"`, `"Not applicable"`, `"Inapplicable"` (and common
  case variants of each)

**Run the script:**
```bash
python scripts/recode_missing.py INPUT.csv [OUTPUT.csv] [--sentinels '[-97,"idk"]'] [--codebook-sentinels VAR_SENTINELS.json]
```

**Flags:**
- `--sentinels JSON_LIST` — extra global sentinels as a JSON list, e.g. `'[-7, "Skip"]'`
- `--codebook-sentinels FILE.json` — per-variable overrides in format:
  `{"income": [-99, 999], "vote": [-9, -8]}` — useful when survey documentation
  specifies different codes per variable (common in ANES, GSS)

**Output:** cleaned CSV + printed recoding report showing which variables were affected
and how many cells changed.

**Tip — choosing sentinels by survey origin:**
See `references/conventions.md` for documented sentinel schemes used by GSS, ANES,
BLS/CPS, US Census/ACS, World Bank LSMS, and WVS.

---

## 2. Applying Survey Weights

**When to use:** The dataset includes a sampling weight column and the user wants
population-representative statistics.

**Weight type guidance:**

| Situation | Weight type | Notes |
|-----------|-------------|-------|
| Descriptive stats for population | Sampling / design weights | Inverse of selection probability |
| Sample demographics ≠ population benchmarks | Post-stratification / raking weights | Calibrated to Census or similar |
| Causal inference within sample | No weights (or discuss) | Weights can inflate variance without improving identification |
| Complex survey (stratified + clustered) | Design weights + SE adjustment | Use `statsmodels` survey module or R `survey` package |

**Modes:**

```bash
# Weighted mean (and unweighted for comparison)
python scripts/apply_weights.py DATA.csv --weight survey_weight --outcome income_k --mode mean

# Weighted proportions for a categorical variable
python scripts/apply_weights.py DATA.csv --weight survey_weight --outcome vote_2020 --mode proportion

# WLS regression
python scripts/apply_weights.py DATA.csv --weight survey_weight --outcome life_sat \
    --predictors income_k employed educ --mode regression

# Stratified means by group
python scripts/apply_weights.py DATA.csv --weight survey_weight --outcome income_k \
    --group gender --mode mean
```

**Dependencies:** `numpy`, `pandas`; `statsmodels` required for `--mode regression`.

---

## 3. Generating a Codebook

**When to use:** The user wants a structured summary of each variable — type, % missing,
unique values with labels, and summary statistics — either for documentation or for a
first exploration of a new dataset.

```bash
# Markdown codebook (default)
python scripts/generate_codebook.py DATA.csv [--labels LABELS.json] [--output codebook.md]

# HTML codebook
python scripts/generate_codebook.py DATA.csv --labels LABELS.json --format html --output codebook.html

# Limit value tables to variables with ≤ 10 unique values
python scripts/generate_codebook.py DATA.csv --max-cats 10
```

**Label dictionary format** (`--labels FILE.json`):
```json
{
  "gender": {
    "label": "Respondent gender",
    "values": { "1": "Male", "2": "Female" }
  },
  "educ": {
    "label": "Highest educational level",
    "values": { "1": "Less than HS", "2": "HS diploma", "3": "Some college", "4": "BA+" }
  }
}
```

**Output per variable:** variable name, label, data type, N missing / % missing,
valid N, min/max/mean/median/std (numeric) or unique value count (categorical),
frequency table with value labels.

**Workflow tip:** run `recode_missing.py` first, then `generate_codebook.py` on the
cleaned file so that missing-value stats reflect true missingness rather than sentinel
contamination.

---

## 4. Panel Data Integrity Checks

**When to use:** The data is in long format (one row per unit × wave) and the user
wants to audit data quality before estimation.

```bash
python scripts/panel_checks.py DATA.csv --id resp_id --wave wave \
    --time-invariant birth_year gender race [--output report.md]
```

**What it checks:**

1. **Duplicate observations** — same (ID, wave) pair appears more than once.
   Usually a merge artifact or double-entry error.

2. **Unbalanced panel** — some units have fewer waves than the maximum observed.
   The report lists which units are missing which waves.

3. **Attrition** — among units present in the first wave, how many are lost by each
   subsequent wave? The report shows N retained, N lost, and % lost per wave.
   High selective attrition is a common threat to external validity in longitudinal studies.

4. **Time-invariant variable consistency** — variables that should not change within a
   unit (e.g., birth year, country of birth, race if treated as fixed) are checked for
   within-unit variation across waves. Flags the unit IDs and the conflicting values.

**Output:** Markdown report saved to disk + summary table printed to stdout.

---

## Using Scripts with Claude (no file system access)

If you cannot run the scripts directly, Claude can replicate the core logic inline using
`pandas` and `numpy` in a code block. Paste a sample of the data and ask Claude to:
- Show which columns contain sentinel codes
- Compute weighted means manually
- Summarize variable distributions
- Flag duplicate or inconsistent rows

Reference the script source in `scripts/` for the exact logic to reproduce.

---

## Example Files

| File | Description |
|------|-------------|
| `examples/sample_raw_survey.csv` | 28-row synthetic panel survey with deliberate quality issues |
| `examples/sample_label_dictionary.json` | Variable labels and value-meaning mappings for the example data |
| `examples/example_output_codebook.md` | Pre-generated codebook for the example data |
| `references/conventions.md` | Sentinel code conventions for GSS, ANES, BLS, Census, LSMS, WVS |

---

## Dependencies

pandas>=1.5

numpy>=1.23

statsmodels>=0.14  # required only for --mode regression

Install: `pip install pandas numpy statsmodels`

