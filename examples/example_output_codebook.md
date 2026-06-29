# Survey Codebook

| | |
|---|---|
| **Observations** | 28 |
| **Variables** | 11 |

---

## `resp_id`
**Label:** Respondent Identifier  
**Type:** Categorical / String  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Unique values:** 10  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `resp_001` |  | 3 | 10.7% |
| `resp_002` |  | 4 | 14.3% |
| `resp_003` |  | 2 | 7.1% |
| `resp_004` |  | 3 | 10.7% |
| `resp_005` |  | 3 | 10.7% |
| `resp_006` |  | 2 | 7.1% |
| `resp_007` |  | 3 | 10.7% |
| `resp_008` |  | 2 | 7.1% |
| `resp_009` |  | 3 | 10.7% |
| `resp_010` |  | 3 | 10.7% |

---

## `wave`
**Label:** Survey Wave (Year)  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [2018.0, 2022.0]  **Mean:** 2019.8571  **Median:** 2020.0  **SD:** 1.6265  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `2018` |  | 10 | 35.7% |
| `2020` |  | 10 | 35.7% |
| `2022` |  | 8 | 28.6% |

---

## `birth_year`
**Label:** Year of Birth  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [1955.0, 1995.0]  **Mean:** 1978.1786  **Median:** 1979.0  **SD:** 11.4699  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `1955` |  | 2 | 7.1% |
| `1962` |  | 2 | 7.1% |
| `1968` |  | 2 | 7.1% |
| `1972` |  | 4 | 14.3% |
| `1973` |  | 1 | 3.6% |
| `1978` |  | 3 | 10.7% |
| `1980` |  | 3 | 10.7% |
| `1985` |  | 3 | 10.7% |
| `1988` |  | 3 | 10.7% |
| `1990` |  | 2 | 7.1% |
| `1995` |  | 3 | 10.7% |

---

## `gender`
**Label:** Gender  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [1.0, 2.0]  **Mean:** 1.5357  **Median:** 2.0  **SD:** 0.5079  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `1` | Male | 13 | 46.4% |
| `2` | Female | 15 | 53.6% |

---

## `race`
**Label:** Race / Ethnicity  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [1.0, 4.0]  **Mean:** 2.2143  **Median:** 2.0  **SD:** 1.1974  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `1` | White, non-Hispanic | 11 | 39.3% |
| `2` | Black, non-Hispanic | 6 | 21.4% |
| `3` | Hispanic | 5 | 17.9% |
| `4` | Other / Multiracial | 6 | 21.4% |

---

## `educ`
**Label:** Highest Educational Attainment  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [1.0, 4.0]  **Mean:** 2.8214  **Median:** 3.0  **SD:** 0.8189  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `1` | Less than high school | 1 | 3.6% |
| `2` | High school diploma or GED | 9 | 32.1% |
| `3` | Some college / associate degree | 12 | 42.9% |
| `4` | Bachelor's degree or higher | 6 | 21.4% |

---

## `income_k`
**Label:** Annual Household Income (thousands USD)  
**Type:** Numeric  
**Missing:** 3 / 28 (10.7%)  
**Valid obs:** 25  
**Range:** [15.0, 120.0]  **Mean:** 47.68  **Median:** 38.0  **SD:** 29.8185  

*(Not listing individual values — 25 unique values present)*  

---

## `employed`
**Label:** Currently Employed (full- or part-time)  
**Type:** Numeric  
**Missing:** 3 / 28 (10.7%)  
**Valid obs:** 25  
**Range:** [0.0, 1.0]  **Mean:** 0.76  **Median:** 1.0  **SD:** 0.4359  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `0.0` | No | 6 | 24.0% |
| `1.0` | Yes | 19 | 76.0% |

---

## `life_sat`
**Label:** Life Satisfaction (1 = Very dissatisfied, 5 = Very satisfied)  
**Type:** Numeric  
**Missing:** 1 / 28 (3.6%)  
**Valid obs:** 27  
**Range:** [2.0, 5.0]  **Mean:** 3.4815  **Median:** 4.0  **SD:** 1.0514  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `2.0` | Dissatisfied | 6 | 22.2% |
| `3.0` | Neutral | 7 | 25.9% |
| `4.0` | Satisfied | 9 | 33.3% |
| `5.0` | Very satisfied | 5 | 18.5% |

---

## `vote_2020`
**Label:** 2020 U.S. Presidential Vote Choice  
**Type:** Numeric  
**Missing:** 10 / 28 (35.7%)  
**Valid obs:** 18  
**Range:** [1.0, 4.0]  **Mean:** 2.5556  **Median:** 2.5  **SD:** 1.149  

| Value | Label | N | % |
|-------|-------|--:|--:|
| `1.0` | Biden (Democrat) | 4 | 22.2% |
| `2.0` | Trump (Republican) | 5 | 27.8% |
| `3.0` | Other candidate | 4 | 22.2% |
| `4.0` | Did not vote / not eligible | 5 | 27.8% |

---

## `survey_weight`
**Label:** Survey Sampling Weight (post-stratified to CPS benchmarks)  
**Type:** Numeric  
**Missing:** 0 / 28 (0.0%)  
**Valid obs:** 28  
**Range:** [0.6, 1.67]  **Mean:** 1.1454  **Median:** 1.135  **SD:** 0.3191  

*(Not listing individual values — 26 unique values present)*  

---
