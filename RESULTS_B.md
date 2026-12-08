# Project B: NYC 311 data quality

I profiled the NYC 311 sample and compared the detector families on controlled corruptions. Run `python reproduce.py` to regenerate this report. Raw trials are in `artifacts/dq_trial_results.json`, the profile in `artifacts/raw_profile.json`, and metrics in `artifacts/metrics_b.json`.

## Dataset and ground truth

NYC Open Data `erm2-nwe9`, requests created in calendar 2023. Saved sample: **12,000** rows, 1,000 per month; the server population-count query returned **3,224,723** at acquisition. Counts below describe the sample, not the census. These are deterministic monthly coverage slices, not a representative random sample. Exact queries, retrieval time and SHA256 are in `data/nyc/manifest.json`.

Disjoint SHA256-key split: 7,180 training, 4,820 holdout; 4,816 structurally screened holdout rows; fixed benchmark control cohort 1,200. Reference relationships and distributions are fit only on training. Socrata numeric strings are explicitly normalized before the contract boundary; ZIP remains a string. Injection labels live outside the rows and are never sent to a detector.

**False-alarm caveat:** controls are structurally screened real rows, not exhaustively human-labelled clean semantic data. We therefore report the control-alert rate as a proxy FAR. A novel category pair or an agency phone number may be legitimate. Reporting these as proven false positives or proven personal-data leaks would be unjustified. Genuine clean semantic FAR needs a reviewed holdout. Hard structural checks do have an explicit contract.

## Real issues and observations

| Observation | Sample count | Example unique keys | Interpretation |
|---|---:|---|---|
| missing_closed_date | 273 | 56412831, 56412985, 56413163 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_descriptor | 198 | 56412729, 56412763, 56413019 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_resolution_description | 171 | 56412534, 56412831, 56412985 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_incident_zip | 173 | 56408061, 56412433, 56412512 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_latitude | 155 | 56408061, 56412433, 56412494 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_longitude | 155 | 56408061, 56412433, 56412494 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| missing_incident_address | 449 | 56408061, 56409451, 56410624 | Completeness observation; validity depends on agency/workflow, not automatically corruption |
| closed_before_created | 16 | 56679057, 56679140, 56679524 | Hard chronology failure |
| mojibake_text | 218 | 56408061, 56409451, 56410624 | Encoding artifact in published text; raw bytes retained |
| closed_status_without_closed_date | 117 | 58052322, 58053565, 58054176 | Workflow inconsistency candidate; agency confirmation needed |
| unassigned_borough | 8 | 56679035, 56679571, 56925601 | Unknown geography; retain as unknown rather than inventing a borough |

Missing closure dates and descriptors are often workflow-valid. Negative durations are hard chronology failures. Mojibake is a separately observed encoding problem, not one of the injected labels. Raw source text is preserved rather than silently repaired. Public contact details may trigger PII candidates; those candidates require contextual review.

## Injection protocol and metrics

Each corruption runs at 1%, 5% and 10%, using seeds 17, 29 and 44, against the same fixed holdout cohort. Rates are targets; eligible-row limits and append-only duplicates produce recorded actual rates. A renamed/dropped column is a batch event and affects every row, so its 1% event switch is not described as 1% damaged cells. Date changes occupy a contiguous mid-batch segment. Duplicate labels mark only the added copies. Near-duplicates change the key, timestamp and text. The PII variants include reserved-domain emails, fictitious 555 numbers, explicitly labelled names and contextual names.

Recall = alerted injected rows / injected rows. Control proxy FAR = alerted control rows / control rows, for that problem. Raw files include TP/FN, actual rates, per-rate results, batch-detection rate and descriptive Wilson intervals. Correlated null-spike rows and schema events make row-wise intervals optimistic; independent batch/customer resampling is needed for deployment confidence.

Throughput and CPU cost below measure execution of the **entire detector family** on each workload, not just the named check. Do not add the twelve per-problem costs together. CPU cost is measured process time projected at USD .04/core-hour. Local rules/statistics use no model tokens; this is not a claim of zero infrastructure cost.

| Problem | Family | Injected recall | Control proxy FAR | Rows/s | USD/million CPU scenario | Explanation |
|---|---|---:|---:|---:|---:|---|
| schema_change | rule | 100.00% | 0.00% | 9,880 | 0.001093 | Predicate + evidence |
| schema_change | statistical | 100.00% | 0.00% | 5,135 | 0.002138 | Support / score + threshold |
| schema_change | hybrid | 100.00% | 0.00% | 3,287 | 0.003247 | Hard alerts + explicit review candidates |
| type_change | rule | 100.00% | 0.00% | 11,015 | 0.001013 | Predicate + evidence |
| type_change | statistical | 100.00% | 0.00% | 4,415 | 0.002476 | Support / score + threshold |
| type_change | hybrid | 100.00% | 0.00% | 3,429 | 0.003199 | Hard alerts + explicit review candidates |
| date_format | rule | 100.00% | 0.00% | 11,303 | 0.000965 | Predicate + evidence |
| date_format | statistical | 100.00% | 0.00% | 5,267 | 0.002058 | Support / score + threshold |
| date_format | hybrid | 100.00% | 0.00% | 3,721 | 0.002958 | Hard alerts + explicit review candidates |
| coordinates_swapped | rule | 100.00% | 0.00% | 11,624 | 0.000948 | Predicate + evidence |
| coordinates_swapped | statistical | 100.00% | 0.00% | 4,933 | 0.002106 | Support / score + threshold |
| coordinates_swapped | hybrid | 100.00% | 0.00% | 3,648 | 0.002974 | Hard alerts + explicit review candidates |
| exact_duplicate | rule | 100.00% | 0.00% | 11,269 | 0.000961 | Predicate + evidence |
| exact_duplicate | statistical | 100.00% | 0.00% | 5,156 | 0.002182 | Support / score + threshold |
| exact_duplicate | hybrid | 100.00% | 0.00% | 3,683 | 0.003006 | Hard alerts + explicit review candidates |
| near_duplicate | rule | 100.00% | 0.00% | 11,574 | 0.000961 | Predicate + evidence |
| near_duplicate | statistical | 100.00% | 0.08% | 5,134 | 0.002152 | Support / score + threshold |
| near_duplicate | hybrid | 100.00% | 0.00% | 3,646 | 0.003006 | Hard alerts + explicit review candidates |
| agency_null_spike | rule | 62.50% | 0.00% | 11,439 | 0.000948 | Predicate + evidence |
| agency_null_spike | statistical | 93.75% | 0.00% | 5,337 | 0.001993 | Support / score + threshold |
| agency_null_spike | hybrid | 93.75% | 0.00% | 3,699 | 0.002942 | Hard alerts + explicit review candidates |
| negative_duration | rule | 100.00% | 0.00% | 11,431 | 0.000948 | Predicate + evidence |
| negative_duration | statistical | 100.00% | 0.00% | 5,281 | 0.002025 | Support / score + threshold |
| negative_duration | hybrid | 100.00% | 0.00% | 3,740 | 0.002974 | Hard alerts + explicit review candidates |
| zip_borough | rule | 100.00% | 0.00% | 11,870 | 0.000932 | Predicate + evidence |
| zip_borough | statistical | 82.64% | 0.00% | 5,244 | 0.002138 | Support / score + threshold |
| zip_borough | hybrid | 100.00% | 0.00% | 3,763 | 0.002910 | Hard alerts + explicit review candidates |
| complaint_descriptor | rule | 100.00% | 0.00% | 10,803 | 0.000981 | Predicate + evidence |
| complaint_descriptor | statistical | 62.85% | 0.08% | 5,238 | 0.002154 | Support / score + threshold |
| complaint_descriptor | hybrid | 100.00% | 0.08% | 3,321 | 0.003279 | Hard alerts + explicit review candidates |
| resolution_status | rule | 100.00% | 0.00% | 11,191 | 0.000965 | Predicate + evidence |
| resolution_status | statistical | 0.00% | 1.08% | 4,936 | 0.002283 | Support / score + threshold |
| resolution_status | hybrid | 100.00% | 1.08% | 3,439 | 0.003183 | Hard alerts + explicit review candidates |
| personal_data | rule | 75.52% | 2.42% | 11,559 | 0.000932 | Predicate + evidence |
| personal_data | statistical | 100.00% | 2.42% | 5,376 | 0.002058 | Support / score + threshold |
| personal_data | hybrid | 100.00% | 2.42% | 3,677 | 0.003006 | Hard alerts + explicit review candidates |

### LLM baseline

Status: **measured**. No simulated LLM was substituted. The live experiment uses a blinded, matched 64-row cohort selected before injection, one seed and 10% corruption, with 700-character field truncation. Its smaller cohort must not be compared as though it had the same statistical power as the main benchmark. Token usage, API wall time, model version and raw outputs are preserved. Quota/network failures are unavailable evidence. A returned response that fails output validation is a measured model failure, scored with no usable detections; it is never converted into a successful clean prediction.

| Problem | LLM recall | LLM control proxy FAR | LLM rows/s | Paid USD/million rows |
|---|---:|---:|---:|---:|
| schema_change | 0.00% | 0.00% | 6 | 91.4156 |
| type_change | 0.00% | 0.00% | 7 | 92.1594 |
| date_format | 0.00% | 0.00% | 7 | 92.2031 |
| coordinates_swapped | 33.33% | 0.00% | 22 | 104.7375 |
| exact_duplicate | 0.00% | 0.00% | 3 | 99.8900 |
| near_duplicate | 0.00% | 0.00% | 1 | 103.2957 |
| agency_null_spike | 0.00% | 0.00% | 6 | 92.2172 |
| negative_duration | 0.00% | 0.00% | 16 | 92.3156 |
| zip_borough | 33.33% | 0.00% | 6 | 100.7422 |
| complaint_descriptor | 50.00% | 0.00% | 10 | 102.8359 |
| resolution_status | 0.00% | 0.00% | 1 | 94.3594 |
| personal_data | 33.33% | 0.00% | 6 | 101.7953 |

Matched-cohort deterministic scores are in `artifacts/metrics_b.json` under `matched_llm_cohort_deterministic`; use those for direct model comparisons.

## Hybrid pipeline, end to end

Rules evaluate hard schema/type/time/geography and identity invariants, plus normalized near-duplicate candidates. Statistics monitor agency null-rate shifts. The fuzzy near-duplicate baseline remains experimental: it did not improve injection recall and raised more control alerts in this run. Category/ZIP, status-text and personal-data suspicions stay visible as `needs_review` candidates. A Gemini batch can add supporting review, with a hard cap of 32 candidate rows. Missing/quota-limited model evidence leaves the row in review; it does not silently pass it or assert that it is corrupt. No LLM can overrule a hard arithmetic/schema constraint.

The mixed benchmark contains 1,220 rows in disjoint corruption segments, preventing one mutation from erasing another. End-to-end wall time: 0.681 seconds; throughput: 1,791 rows/s. Candidate rows: 82; model-reviewed: 0; deferred: 82. Model review status: rejected_output; validation error: LLM alert failed schema/range validation. Actual model invoice assumed for free-tier run: USD 0; projected paid model cost from available real calls: USD 0.004810. A deferred candidate is a detection, not a completed adjudication.

| Mixed corruption | Detected / injected | Recall |
|---|---:|---:|
| schema_change | 100/100 | 100.00% |
| type_change | 10/10 | 100.00% |
| date_format | 10/10 | 100.00% |
| coordinates_swapped | 10/10 | 100.00% |
| exact_duplicate | 10/10 | 100.00% |
| near_duplicate | 10/10 | 100.00% |
| agency_null_spike | 0/10 | 0.00% |
| negative_duration | 10/10 | 100.00% |
| zip_borough | 10/10 | 100.00% |
| complaint_descriptor | 10/10 | 100.00% |
| resolution_status | 10/10 | 100.00% |
| personal_data | 10/10 | 100.00% |

A null spike concentrated in one small segment can disappear when diluted into a larger agency batch; the mixed result is retained even if it misses. Production aggregation must align with the producer, agency and time window rather than blindly mixing a whole day.

## Scale design: 50 million rows/day, 120 customers (under two pages)

**Capacity is a projection, not a distributed benchmark.** Assume 50 million rows total across 120 customers, not per customer: average 578.7 rows/s. At the measured mixed throughput, one serial process would need 7.76 hours/day. The laptop figure excludes source/network/storage, scheduler overhead, cross-batch state and burst load. A tenfold arrival burst is 5,787.0 rows/s. Partition by customer and producer; size workers from a real burst/load test and leave headroom.

**Rules:** Define a versioned contract per customer/producer rather than a global 311 schema. Column alias changes are reviewed schema migrations. Hard failures quarantine affected partitions before dashboard publication; missing-but-allowed fields remain null. Compile cheap predicates into vectorized columnar batches. Cache immutable reference relations, and attach contract/source version, row key and observed value to every alert.

**Statistics:** Maintain agency/producer-specific windows and minimum-support requirements. Use training snapshots plus streaming counts, not a continually retrained baseline that can absorb corruption. Monitor multiple-testing alert volume, seasonal changes and schema drift. For near-duplicates, use keyed time-window state and content hashes; the laptop implementation blocks by agency/problem/address and inspects at most 25 candidates, so it can miss long or cross-batch duplicates. Distributed state retention and late arrivals need explicit policies.

**LLM:** Keep it out of hard invariants. The supplied evidence does not yet establish a Gemini advantage, so mandatory LLM review is not a justified launch dependency. Use it as an experiment on ambiguous semantic candidates and a blinded sample. Batch and deduplicate repeated narratives, redact sensitive customer content before any production external review, cap tokens/requests per tenant, and queue work during quota outages. The model's text and a human adjudication are separate records.

**Cost scenario:** A cap of 32 reviewed rows per 1,200 source rows permits up to 1,333,333 reviews/day. If amortized context/input is 500 tokens and output is 30 tokens per reviewed row, at the explicitly configured USD .30/2.50 per million tokens that is USD 300/day for model tokens. These are planning assumptions, not measured Gemini usage. At 120 customers the mean is USD 2.50/customer/day only if volumes are equal. A 0.1% random audit means 50,000 rows/day and USD 11.25/day under the same token assumptions. Real cost must use the recorded request overhead, retries and candidate prevalence.

**Alert quality:** Route errors, warnings and review candidates differently. Publish dashboards only after hard checks pass; show or hold semantic candidates according to each customer's stated quality SLA. Review examples from both alerted and unalerted rows. Measure true FAR, recall and queue completion against blinded human labels before claiming semantic correctness. Injection recall is useful for regression and can be high for simple templates while real-world recall remains unknown.
