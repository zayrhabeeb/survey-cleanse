# Survey Missing-Value / Sentinel Code Conventions

This reference documents how major survey programs encode missing, refused, inapplicable,
and don't-know responses. Use this alongside `--codebook-sentinels` to configure
`recode_missing.py` for the exact scheme your dataset uses.

---

## General Principle

Survey organisations almost never store a true `NULL` or `NaN`. Instead they reserve
specific numeric or string codes within each variable's range. These codes must be
recoded before any statistical analysis. The specific codes differ across surveys,
across variables *within* the same survey, and sometimes across waves of the same survey.
Always consult the survey's official codebook or user guide before recoding.

---

## GSS — General Social Survey (NORC)

**Data source:** University of Chicago / NORC  
**Format:** SAS, SPSS, Stata, R  
**Reference:** https://gss.norc.org/Get-The-Data

| Code | Meaning | Notes |
|-----:|---------|-------|
| 0 | IAP — Inapplicable | Asked only of a subsample or not applicable to this respondent |
| 8 | DK — Don't know | Respondent did not know the answer |
| 9 | NA — No answer | Refusal or missing for other reasons |
| 98 | DK (for 100-point scales) | Used when the response range is 0–100 |
| 99 | NA (for 100-point scales) | |
| 998 | DK (for ranges 0–1000) | Rare; check individual variable |
| 999 | NA (for ranges 0–1000) | |

**Tip:** GSS variables are documented in the [GSS Codebook](https://gss.norc.org/documents/codebook/gss_codebook.pdf).
The code `0 = IAP` is especially important — it is legitimately zero for some variables,
so recode it only for the specific variables where IAP is documented as the meaning.

**Recommended `--codebook-sentinels`:**
```json
{
  "SEI": [0, 98, 99],
  "INCOME": [0, 98, 99],
  "EDUC": [98, 99],
  "AGE": [98, 99]
}
```

---

## ANES — American National Election Studies

**Data source:** University of Michigan / Stanford  
**Reference:** https://electionstudies.org/data-center/

| Code | Meaning |
|-----:|---------|
| -9 | Refused / Not stated |
| -8 | Don't know |
| -7 | Deleted due to incomplete interview |
| -6 | No pre-election interview completed |
| -5 | Not asked in survey version |
| -4 | Technical error / wild code |
| -3 | Restricted access |
| -2 | Missing |
| -1 | Inapplicable (filter skip) |

**Notes:**
- All ANES missing codes are negative, which makes global recoding straightforward.
- The 2020 and 2022 time series use consistent coding; the pre-1990 cumulative file
  occasionally uses positive codes like `9`, `99`.

**Recommended `--sentinels`:**
```
python recode_missing.py anes_data.csv --sentinels '[-9,-8,-7,-6,-5,-4,-3,-2,-1]'
```

---

## BLS / CPS — Bureau of Labor Statistics / Current Population Survey

**Data source:** U.S. Bureau of Labor Statistics  
**Reference:** https://www.bls.gov/cps/documentation.htm

| Code | Meaning |
|-----:|---------|
| -1 | Not in universe (NIU) — question not asked of this respondent |
| -2 | Don't know |
| -3 | Refused |

**Notes:**
- CPS microdata uses negative codes consistently since the 1990s redesign.
- "Not in universe" (`-1`) is conceptually different from "refused" (`-3`) and may
  deserve separate treatment (e.g., a dummy indicator for NIU rather than simple NaN).
- IPUMS-CPS harmonizes codes across years; consult the IPUMS variable description.

---

## U.S. Census / ACS — American Community Survey

**Data source:** U.S. Census Bureau  
**Reference:** https://www.census.gov/programs-surveys/acs

The Census Bureau uses several systems depending on file format:

| Format | Missing indicator |
|--------|------------------|
| Stata `.dta` | `.` (system missing) |
| PUMS CSV | `N` for N/A; blank for allocated/edited values (see flags) |
| SAS transport | `.` |
| Summary file | Large placeholder values (vary by table) |

**Notes:**
- ACS Public Use Microdata Sample (PUMS) represents N/A with the character `"N"` in
  string fields and with specific numeric codes documented per variable.
- Allocation flags (`*ALLOC` variables) indicate that a value was imputed rather than
  collected; these are not missing but should be flagged in analysis.
- Income variables in ACS PUMS top-code at varying thresholds by state and year.

---

## World Bank LSMS — Living Standards Measurement Study

**Data source:** World Bank Development Research Group  
**Reference:** https://microdata.worldbank.org

| Code | Meaning | Frequency |
|-----:|---------|-----------|
| -99 | Missing / Don't know | Very common |
| -9 | Don't know | Common in older waves |
| 9999 | Not applicable / Missing (for larger-scale vars) | Common |
| 999 | Missing (for medium-scale vars) | Common |
| 99 | Missing (for small-scale vars, e.g., age) | Sometimes |

**Notes:**
- LSMS codes vary **significantly by country and wave**. Ethiopia ERSS, Nigeria GHS,
  Tanzania NPS, and Uganda UNPS each have slight differences. Always consult the
  country-specific documentation.
- Many LSMS files are distributed as Stata `.dta` with value labels; reading these
  in Python requires `pyreadstat` or `pandas.read_stata`.

**Recommended `--sentinels`:**
```
python recode_missing.py lsms_data.csv --sentinels '[-99,-9,999,9999]'
```

---

## WVS — World Values Survey

**Data source:** World Values Survey Association  
**Reference:** https://www.worldvaluessurvey.org/WVSContents.jsp

| Code | Meaning |
|-----:|---------|
| -1 | Don't know |
| -2 | No answer |
| -3 | Not applicable |
| -4 | Not asked in this survey version |
| -5 | Missing; unknown |

**Notes:**
- WVS waves 1–7 use a consistent negative-code scheme.
- Some items use `0 = No` as a valid response; do **not** recode `0` globally.

**Recommended `--sentinels`:**
```
python recode_missing.py wvs_data.csv --sentinels '[-1,-2,-3,-4,-5]'
```

---

## Eurobarometer

**Data source:** European Commission / GESIS  
**Reference:** https://www.gesis.org/eurobarometer-data-service/

| Code | Meaning |
|-----:|---------|
| 0 | Not applicable / Inap. |
| 7 | Refusal (on 1–5 or 1–6 scales) |
| 8 | Don't know |
| 9 | No answer |
| 97 | Refusal (on longer scales) |
| 98 | Don't know (on longer scales) |
| 99 | No answer (on longer scales) |

**Notes:**
- Eurobarometer uses positive high-end codes, which can collide with legitimate values
  on some scales. Use per-variable `--codebook-sentinels` rather than global recoding.
- GESIS distributes harmonised "Trend File" versions that may already handle some recodes.

---

## IPUMS (Integrated Public Use Microdata Series)

**Data source:** IPUMS / University of Minnesota  
**Reference:** https://ipums.org

IPUMS harmonises dozens of censuses and surveys. Missing code conventions depend on the
underlying source, but common patterns:

| Placeholder | Meaning |
|-------------|---------|
| `0` | N/A (varies by variable — check variable description) |
| `9` | Unknown / Missing (1-digit vars) |
| `99` | Unknown (2-digit vars) |
| `999` | Unknown (3-digit vars) |
| `9999` | Unknown (4-digit vars) |
| `99999` | Unknown (5-digit vars) |

**Tip:** Always use the IPUMS variable viewer to confirm which codes are "N/A" vs.
valid values before recoding. For IPUMS-USA and IPUMS-CPS the pattern is nearly always
"all nines" or "all zeros" at the top of the variable's numeric range.

---

## DHS — Demographic and Health Surveys

**Data source:** USAID / ICF  
**Reference:** https://dhsprogram.com

| Code | Meaning |
|-----:|---------|
| 97 | Inconsistent |
| 98 | Don't know |
| 99 | Missing / No response |
| 9997 | Inconsistent (for larger ranges) |
| 9998 | Don't know (for larger ranges) |
| 9999 | Missing (for larger ranges) |

---

## Summary Comparison Table

| Survey | Primary missing codes | Notes |
|--------|----------------------|-------|
| GSS | 0 (IAP), 8 (DK), 9 (NA) | Use per-variable; 0 is valid elsewhere |
| ANES | −9 to −1 | All negatives safe to recode globally |
| BLS/CPS | −1 to −3 | −1 = NIU (not missing — consider separately) |
| ACS/Census | "N", `.` | Format-dependent |
| LSMS | −99, −9, 999, 9999 | Varies by country/wave |
| WVS | −1 to −5 | Consistent across waves |
| Eurobarometer | 0, 7–9, 97–99 | Use per-variable |
| IPUMS | 0, 9, 99, 999, 9999 | "All nines" pattern |
| DHS | 97–99, 9997–9999 | Consistent |

---

*Last reviewed: 2026. Always cross-check against the current official codebook —
sentinel schemes occasionally change between survey waves.*
