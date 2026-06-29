# survey-cleanse

> A Claude Skill for economists and data scientists who work with messy survey and panel data.

**Author:** [zayrhabeeb](https://github.com/zayrhabeeb)  
**License:** MIT  

---

## What is a Claude Skill?

A Claude Skill is a Markdown file (`SKILL.md`) you install into Claude that gives it
domain-specific knowledge, scripts, and reference material. When you describe a task that
matches the skill's trigger phrases, Claude automatically loads the skill's instructions
and knows how to use its bundled scripts and references — no copy-pasting required.

Skills work in two environments:

| Environment | How to install |
|-------------|---------------|
| **Claude.ai** (web / mobile) | Settings → Capabilities → Skills → drag-and-drop `SKILL.md` |
| **Claude Code** (CLI) | Reference the skill directory in `.claude/settings.json` or use `/skills add` |
| **Claude API** | Embed `SKILL.md` content in a system prompt |

---

## What This Skill Does

`survey-cleanse` automates four common survey-data cleaning tasks:

### 1. Recode Missing-Value Sentinel Codes → NaN
Survey data rarely uses real `null`/`NaN`. Instead, responses like "Don't know" or
"Refused" are encoded as numeric codes (`-99`, `-98`, `998`, `999`) or strings
(`"DK"`, `"N/A"`). Left unrecoded, these corrupt means, regressions, and cross-tabs.

`recode_missing.py` recodes a configurable set of sentinels to `NaN` and prints a
report of every column and cell it changed.

### 2. Apply Survey Weights Correctly
Complex surveys use sampling weights (inverse selection probabilities) or post-
stratification weights (raking/calibration). `apply_weights.py` computes weighted
means, weighted proportions, and runs WLS regression via `statsmodels`, with printed
guidance on which weight type to use.

### 3. Auto-Generate a Codebook
`generate_codebook.py` reads a CSV (and optional label dictionary JSON) and outputs
a clean Markdown or HTML codebook: variable name, human label, type, % missing,
unique value counts with value labels, and summary statistics.

### 4. Flag Panel Data Quality Issues
`panel_checks.py` audits long-format panel data for: duplicate (ID × wave) observations,
unbalanced panels, attrition over time, and time-invariant variables (e.g., birth year)
that change within a respondent across waves.

---

## Installation

### Claude.ai (web)

1. Clone or download this repo:
   ```bash
   git clone https://github.com/zayrhabeeb/survey-cleanse.git
   ```
2. Open [claude.ai](https://claude.ai) → **Settings** → **Capabilities** → **Skills**
3. Drag `SKILL.md` into the Skills panel (or click **Upload skill**)
4. Claude will now automatically trigger this skill when you describe survey-cleaning tasks.

### Claude Code (CLI)

```bash
# From your project directory:
claude skill add /path/to/survey-cleanse/SKILL.md
```

Or reference it in `.claude/settings.json`:
```json
{
  "skills": ["./survey-cleanse/SKILL.md"]
}
```

### Python dependencies (for running scripts directly)

```bash
pip install pandas numpy statsmodels
```

---

## Quick Start

The `examples/` directory contains a 28-row synthetic panel survey with deliberate
quality issues baked in. Run all four tools against it:

```bash
cd survey-cleanse

# 1. Recode sentinel codes (-99, 999, -98, "Don't know") to NaN
python scripts/recode_missing.py examples/sample_raw_survey.csv \
    examples/sample_raw_survey_cleaned.csv

# 2. Generate a labelled Markdown codebook
python scripts/generate_codebook.py examples/sample_raw_survey_cleaned.csv \
    --labels examples/sample_label_dictionary.json \
    --output examples/example_output_codebook.md

# 3. Check panel integrity (duplicates, balance, attrition, time-invariant consistency)
python scripts/panel_checks.py examples/sample_raw_survey.csv \
    --id resp_id --wave wave \
    --time-invariant birth_year gender

# 4. Weighted mean of income by gender
python scripts/apply_weights.py examples/sample_raw_survey_cleaned.csv \
    --weight survey_weight --outcome income_k --group gender --mode mean
```

---

## Example: Recoding Report

Running `recode_missing.py` on the example data produces:

```
Reading examples/sample_raw_survey.csv ...
Shape: 28 rows × 11 columns

Cleaned data written to: examples/sample_raw_survey_cleaned.csv

── Recoding Report ──────────────────────────────────
  income_k      2 cells  (-99.0, 999.0 → NaN)
  employed      2 cells  (-98.0, Don't know → NaN)
  life_sat      1 cells  (-98.0 → NaN)
  vote_2020    10 cells  (-99.0 → NaN)

  Total cells recoded: 15
```

## Example: Panel Check Summary

```
Running panel checks on sample_raw_survey.csv: 28 rows · 10 units · 3 waves

── Summary ─────────────────────────────────────────────
  Duplicates       : 2 duplicate rows  (1 units affected)
  Balance          : 3 / 10 units unbalanced
  Attrition        : 3 units lost by wave 2022 (30.0% of baseline)
  Time-invariant   : 1 / 2 checked variables have inconsistencies
```

The full Markdown report (saved to disk) shows which respondent (`resp_004`) has an
inconsistent `birth_year` and which respondent (`resp_002`) has a duplicate wave-2020 row.

---

## Script Reference

### `scripts/recode_missing.py`

```
python scripts/recode_missing.py INPUT.csv [OUTPUT.csv]
    [--sentinels '[-97, "idk"]']
    [--codebook-sentinels VAR_SENTINELS.json]
```

| Flag | Description |
|------|-------------|
| `--sentinels JSON` | Extra global sentinels as a JSON list |
| `--codebook-sentinels FILE` | Per-variable sentinel map `{"income": [-99, 999]}` |

### `scripts/apply_weights.py`

```
python scripts/apply_weights.py INPUT.csv
    --weight WEIGHT_COL --outcome OUTCOME_COL
    [--predictors VAR1 VAR2 ...]
    [--group GROUP_COL]
    [--mode mean|proportion|regression]
```

### `scripts/generate_codebook.py`

```
python scripts/generate_codebook.py INPUT.csv
    [--labels LABELS.json]
    [--output OUTPUT.md]
    [--format md|html]
    [--max-cats N]
```

### `scripts/panel_checks.py`

```
python scripts/panel_checks.py INPUT.csv
    --id ID_COL --wave WAVE_COL
    [--time-invariant COL1 COL2 ...]
    [--output REPORT.md]
```

---

## Repo Structure

```
survey-cleanse/
├── SKILL.md                          Claude Skill definition (trigger phrases + instructions)
├── scripts/
│   ├── recode_missing.py             Recode sentinel codes → NaN
│   ├── apply_weights.py              Weighted stats and WLS regression
│   ├── generate_codebook.py          Auto-generate Markdown/HTML codebook
│   └── panel_checks.py              Panel integrity audit
├── references/
│   └── conventions.md               Sentinel code schemes: GSS, ANES, BLS, Census, LSMS, WVS
├── examples/
│   ├── sample_raw_survey.csv         Synthetic 28-row panel dataset with deliberate issues
│   ├── sample_label_dictionary.json  Variable and value labels for the example data
│   └── example_output_codebook.md   Pre-generated codebook for the example data
├── tests/
│   └── test_cases.json              Skill trigger and end-to-end test prompts
├── README.md
├── LICENSE                           MIT
└── .gitignore
```

---

## Survey Convention Reference

`references/conventions.md` documents sentinel code schemes for:
GSS, ANES, BLS/CPS, U.S. Census/ACS, World Bank LSMS, WVS, Eurobarometer, IPUMS, and DHS.

Consult it when your dataset comes from a named survey and you need to configure the exact
sentinels for `--codebook-sentinels`.

---

## Contributing

Issues and pull requests welcome at [github.com/zayrhabeeb/survey-cleanse](https://github.com/zayrhabeeb/survey-cleanse).

Please open an issue before submitting a large PR so we can discuss the approach first.

---

## License

MIT License — see [LICENSE](LICENSE). Copyright 2026 zayrhabeeb.
