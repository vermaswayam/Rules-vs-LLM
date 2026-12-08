"""Generate reported measurements from raw artifacts; prose decisions stay explicit."""

from common.io import ROOT, read_json


def pct(value):
    return "N/A" if value is None else f"{value*100:.2f}%"


def number(value, digits=3):
    return "N/A" if value is None else f"{value:,.{digits}f}"


def save(name, lines):
    (ROOT / name).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


# Build all three reports from the saved Project A and B metrics.
def render(a, b):
    methods = a["methods"]
    old, compiled, llm = (methods[k] for k in ["hand_rules", "compiled_codex", "llm_query"])
    lines = [
        "# Project A: salary tax",
        "",
        "I compared the three tax approaches using the recorded evidence. Run `python reproduce.py` to regenerate this report; machine-readable results are in `artifacts/metrics_a.json`, `tax_case_results.json` and `tax_llm_results.json`.",
        "",
        "## Evidence status",
        "",
        f"{old['case_count']} frozen cases, each with expected old and new tax, spanning both financial years. {a['parser']['correct']}/{a['parser']['total']} hand-labelled language descriptions pass. Official calculator observations verified: **{a['official_checks_verified']}/30**. Gemini query status: **{llm['status']}**. Unmeasured cells are not model scores.",
        "",
        "The offline compiled candidate was authored by Codex, not Gemini. Its source and review status are recorded in `project_a/policies/PROVENANCE.md`. Gemini compilation is a separate, resumable experiment. No human review or Gemini calls are invented.",
        "",
        "## Comparison",
        "",
        "| Implementation | Cases | Both regimes exact | Identical 10 calls | Median / p95 ms | USD / 1,000 CPU scenario | USD / 1,000 model | Traceability |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for key, label in [
        ("hand_rules", "Hand rules"),
        ("compiled_codex", "LLM-compiled (Codex candidate)"),
    ]:
        row = methods[key]
        lines.append(
            f"| {label} | {row['case_count']} | {pct(row['rupee_exact_both_regimes'])} | {row['cases_with_identical_10_repeats']}/{row['case_count']} | {number(row['latency_ms_median'])} / {number(row['latency_ms_p95'])} | {number(row['cpu_scenario_usd_per_1000'],6)} | 0 | Reconciling ledger, {pct(row['clause_ledger_fraction'])} clause coverage |"
        )
    lines.append(
        f"| Gemini query | {llm['measured_cases']} measured / {llm['selected_cases']} selected | {pct(llm.get('accuracy_including_invalid_outputs'))} | {llm.get('unique_answers_over_10') if llm.get('unique_answers_over_10') is not None else 'N/A'} unique answers / 10 | {number(llm['latency_ms_median'])} / N/A | N/A | {number(llm['paid_usd_per_1000'],6)} | Prose clauses; arithmetic not mechanically auditable |"
    )
    lines += [
        "",
        f"CPU projection assumes USD {a['cost_assumption_cpu_usd_per_hour']}/core-hour, using measured process CPU time. It is not a measured cloud bill. Model projections use actual API token usage when available and configured paid prices; free-tier invoice is conditional on the account actually being free. Laptop latency changes between runs. Both deterministic paths use the same fixed interpreter, so this measures policy-authoring approaches, not independent execution algorithms.",
        "",
        "### How the expected answers were built",
        "",
        "The initial 756-case core was written before the production engine. The frozen corpus was then expanded to cover deduction-cap boundaries and the ends of rebate marginal-relief intervals. `project_a/tests/oracle.py` uses independent closed-form cumulative slab bases; production integrates bands and emits a ledger. `scripts/build_tax_fixtures.py` is fixture-authoring code, deliberately excluded from reproduction. The corpus includes +/-1, +/-5 and +/-11 around slab, rebate and surcharge boundaries, age 59/60/79/80, residents/nonresidents, HRA periods, health and loan caps. Manual anchors independently check INR 71,500 for FY24 gross salary 12 lakh and zero for FY25 gross salary 12.75 lakh. Independent official-asset checks cover net-income arithmetic on 30 profiles; shared interpretation errors in unverified deduction eligibility remain possible.",
        "",
        "Final tax uses section 288B nearest-INR-10 rounding; the pre-rounding rupee/decimal amount is retained. Section 288A income rounding happens before slab tax. A claim of rupee exactness means equality of the integer payable, not floating-point tolerance.",
        "",
        "### Plain-language handling",
        "",
        "The deterministic parser accepts a deliberately narrow high-precision vocabulary including lakh/crore, monthly amounts, Hinglish and AY-to-FY conversion. It requires year, gross-salary period, age, tax residency and an explicit statement about deductions. It returns questions for HRA, medical or housing eligibility, incomplete inputs, CTC/take-home and conflicts. Complex inputs are completed through structured fields. It never passes an ambiguous description into the tax engine. The 50 examples are a small, hand-labelled development corpus, not a general language benchmark.",
        "",
        "### Official validation",
        "",
        "`project_a/tests/fixtures/official_checks.json` contains 30 checked salary profiles and both official outputs. The deployed official site asset `data/official_calculator/calculator.js` was executed unchanged in an isolated Node VM, with UI state supplied by a thin wrapper. Raw official outputs, input binding and asset hash are saved; `scripts/verify_official.py` replays them on every run. All 60 answers agree after converting the official rupee-rounded display to statutory section 288B final rounding. This is independent official-calculator-code validation, not manual browser interaction. The calculator accepts net taxable income, so it does not independently verify HRA or deduction eligibility. Re-execute with `node scripts/run_official.mjs` when Node is installed.",
        "",
        "## Task 5: law changes",
        "",
        f"A deliberately stale FY24 policy, incorrectly labelled FY25 to bypass the guard, produced **{a['migration']['stale_policy_silent_failures_without_guard']}/{a['migration']['new_year_cases']}** silent wrong comparisons. With an intact year guard, a mismatched policy raises before tax is returned. The regression suite detects all recorded mutants.",
        "",
        "| Path | Measured update operation | Seconds | Failures after gate |",
        "|---|---|---:|---:|",
    ]
    for key, label in [("hand_rules", "Hand rules"), ("compiled_codex", "Compiled policy")]:
        row = a["migration"]["measurements"][key]
        lines.append(
            f"| {label} | Patch {', '.join(row['changed_fields'])}; validate FY25 fixtures | {number(row['patch_and_validation_seconds'],6)} | {row['remaining_failures']} |"
        )
    row = a["migration"]["measurements"]["llm_query"]
    lines.append(
        f"| Query-time LLM | Load new source bundle only; model update not measured | {number(row['bundle_load_seconds'],6)} | N/A |"
    )
    lines += [
        "",
        "These timings are controlled patch-and-test wall time. They exclude reading the Budget, original implementation and human review; those durations were not recorded and are not reconstructed. The full new-year tests, not the apparent speed of changing a prompt, determine readiness.",
        "",
        "| Incomplete update | Wrong regime outputs caught |",
        "|---|---:|",
    ]
    for key, count in a["migration"]["one_field_mutation_wrong_regime_results"].items():
        lines.append(f"| Retain FY24 `{key}` | {count} |")
    stale = a["migration"]["llm_stale_bundle_experiment"]
    lines += [
        "",
        f"LLM stale-source migration probe: {stale['status']}; {len(stale['results'])}/{stale['probe_count']} real responses. Silent wrong responses observed: {sum(r['silent_wrong'] for r in stale['results']) if stale['results'] else 'N/A'}.",
        "",
        "| Gemini compilation | Status | Actual API seconds | Projected paid USD |",
        "|---|---|---:|---:|",
    ]
    for year, row in a["gemini_compilation"].items():
        lines.append(
            f"| {year} | {row['status']} | {number(row.get('latency_seconds'))} | {number(row.get('paid_usd'),6)} |"
        )
    lines += [
        "",
        "## Final design for 100,000 users (under two pages)",
        "",
        f"**Ship a rule-based calculation core.** It passed the full frozen corpus with identical repeated answers, and its signed tax ledger reconciles to payable. Gemini returned both tax amounts exactly on {pct(llm.get('accuracy_including_invalid_outputs'))} of {llm['measured_cases']} measured profiles in the fixed 200-case cohort. Its median API latency was {number(llm.get('latency_ms_median'))} ms and its explanation is not a reconciling ledger. The model cohort is a targeted boundary sample, not a population estimate.",
        "",
        "**Input: rule validation, optionally hybrid extraction later.** Keep the structured form and conservative parser. Ask the user to confirm extracted facts and deduction eligibility before calculating. An LLM could widen language coverage, but that is not implemented or measured as a winning component here. It must supply evidence spans and nulls for unknowns; it must not invent residency, a salary period or eligible expenses. Employer NPS, professional tax, arrears, foreign tax and other heads are outside this deliberately stated scope.",
        "",
        "**Policy preparation: hybrid authoring with deterministic execution.** The compiler emits a small JSON policy, not arbitrary code. Schema checks and the frozen suite reject bad candidates; the runtime never promotes them automatically. The bundled Codex candidate demonstrates the pattern. Because both policies share the interpreter, identical results establish that candidate, not general trust in an LLM compiler. Eligibility logic such as HRA and 80D remains readable code and must be reviewed when law changes.",
        "",
        "**Budget updates: versioned rule deployment.** Pin source hashes, financial year and policy hash to every calculation. Add next-year fixtures and official calculator observations before deployment, diff every changed field, and replay old-year cases to ensure they stay unchanged. Include deliberate stale-slab/rebate mutations and require the gate to fail. Run the old and proposed policies in shadow mode, review unexpected deltas, and retain a rollback artifact. A new year is never inferred from today's date.",
        "",
        "**Operations:** Cache immutable policies once per worker. Keep request arithmetic stateless, store only consented inputs and the output ledger, and avoid model calls on the request path. Total registered users alone does not determine load; capacity planning needs peak calculations/second. Benchmark the HTTP service under that workload before making an SLA claim. Source-linked ledgers make support and interview explanations possible without relying on a generated paragraph.",
        "",
    ]
    save("RESULTS_A.md", lines)

    manifest, split = b["dataset_manifest"], b["split"]
    lines = [
        "# Project B: NYC 311 data quality",
        "",
        "I profiled the NYC 311 sample and compared the detector families on controlled corruptions. Run `python reproduce.py` to regenerate this report. Raw trials are in `artifacts/dq_trial_results.json`, the profile in `artifacts/raw_profile.json`, and metrics in `artifacts/metrics_b.json`.",
        "",
        "## Dataset and ground truth",
        "",
        f"NYC Open Data `erm2-nwe9`, requests created in calendar 2023. Saved sample: **{manifest['rows']:,}** rows, 1,000 per month; the server population-count query returned **{int(manifest['population'][0]['total']):,}** at acquisition. Counts below describe the sample, not the census. These are deterministic monthly coverage slices, not a representative random sample. Exact queries, retrieval time and SHA256 are in `data/nyc/manifest.json`.",
        "",
        f"Disjoint SHA256-key split: {split['train']:,} training, {split['holdout']:,} holdout; {split['structurally_valid_holdout']:,} structurally screened holdout rows; fixed benchmark control cohort {split['benchmark_control_rows']:,}. Reference relationships and distributions are fit only on training. Socrata numeric strings are explicitly normalized before the contract boundary; ZIP remains a string. Injection labels live outside the rows and are never sent to a detector.",
        "",
        "**False-alarm caveat:** controls are structurally screened real rows, not exhaustively human-labelled clean semantic data. We therefore report the control-alert rate as a proxy FAR. A novel category pair or an agency phone number may be legitimate. Reporting these as proven false positives or proven personal-data leaks would be unjustified. Genuine clean semantic FAR needs a reviewed holdout. Hard structural checks do have an explicit contract.",
        "",
        "## Real issues and observations",
        "",
        "| Observation | Sample count | Example unique keys | Interpretation |",
        "|---|---:|---|---|",
    ]
    for name, row in b["profile"]["issues"].items():
        if row["count"]:
            lines.append(
                f"| {name} | {row['count']:,} | {', '.join(str(k) for k in row['example_keys'][:3])} | {row['interpretation']} |"
            )
    lines += [
        "",
        "Missing closure dates and descriptors are often workflow-valid. Negative durations are hard chronology failures. Mojibake is a separately observed encoding problem, not one of the injected labels. Raw source text is preserved rather than silently repaired. Public contact details may trigger PII candidates; those candidates require contextual review.",
        "",
        "## Injection protocol and metrics",
        "",
        "Each corruption runs at 1%, 5% and 10%, using seeds 17, 29 and 44, against the same fixed holdout cohort. Rates are targets; eligible-row limits and append-only duplicates produce recorded actual rates. A renamed/dropped column is a batch event and affects every row, so its 1% event switch is not described as 1% damaged cells. Date changes occupy a contiguous mid-batch segment. Duplicate labels mark only the added copies. Near-duplicates change the key, timestamp and text. The PII variants include reserved-domain emails, fictitious 555 numbers, explicitly labelled names and contextual names.",
        "",
        "Recall = alerted injected rows / injected rows. Control proxy FAR = alerted control rows / control rows, for that problem. Raw files include TP/FN, actual rates, per-rate results, batch-detection rate and descriptive Wilson intervals. Correlated null-spike rows and schema events make row-wise intervals optimistic; independent batch/customer resampling is needed for deployment confidence.",
        "",
        "Throughput and CPU cost below measure execution of the **entire detector family** on each workload, not just the named check. Do not add the twelve per-problem costs together. CPU cost is measured process time projected at USD .04/core-hour. Local rules/statistics use no model tokens; this is not a claim of zero infrastructure cost.",
        "",
        "| Problem | Family | Injected recall | Control proxy FAR | Rows/s | USD/million CPU scenario | Explanation |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in b["summary"]:
        lines.append(
            f"| {row['problem']} | {row['family']} | {pct(row['recall'])} | {pct(row['control_alert_rate_proxy_far'])} | {number(row['throughput_rows_second'],0)} | {number(row['cpu_scenario_usd_per_million'],6)} | {'Predicate + evidence' if row['family']=='rule' else 'Support / score + threshold' if row['family']=='statistical' else 'Hard alerts + explicit review candidates'} |"
        )
    lines += [
        "",
        "### LLM baseline",
        "",
        f"Status: **{b['llm_status']}**. No simulated LLM was substituted. The live experiment uses a blinded, matched {b['llm_cohort_rows']}-row cohort selected before injection, one seed and 10% corruption, with 700-character field truncation. Its smaller cohort must not be compared as though it had the same statistical power as the main benchmark. Token usage, API wall time, model version and raw outputs are preserved. Quota/network failures are unavailable evidence. A returned response that fails output validation is a measured model failure, scored with no usable detections; it is never converted into a successful clean prediction.",
        "",
        "| Problem | LLM recall | LLM control proxy FAR | LLM rows/s | Paid USD/million rows |",
        "|---|---:|---:|---:|---:|",
    ]
    llm_by_problem = {r["problem"]: r for r in b["llm_summary"]}
    for problem in [r["problem"] for r in b["summary"] if r["family"] == "rule"]:
        row = llm_by_problem.get(problem, {})
        lines.append(
            f"| {problem} | {pct(row.get('recall'))} | {pct(row.get('control_alert_rate_proxy_far'))} | {number(row.get('throughput_rows_second'),0)} | {number(row.get('paid_usd_per_million'),4)} |"
        )
    if b["matched_llm_cohort_deterministic"]:
        lines += [
            "",
            "Matched-cohort deterministic scores are in `artifacts/metrics_b.json` under `matched_llm_cohort_deterministic`; use those for direct model comparisons.",
        ]
    mixed = b["mixed_hybrid"]
    lines += [
        "",
        "## Hybrid pipeline, end to end",
        "",
        "Rules evaluate hard schema/type/time/geography and identity invariants, plus normalized near-duplicate candidates. Statistics monitor agency null-rate shifts. The fuzzy near-duplicate baseline remains experimental: it did not improve injection recall and raised more control alerts in this run. Category/ZIP, status-text and personal-data suspicions stay visible as `needs_review` candidates. A Gemini batch can add supporting review, with a hard cap of 32 candidate rows. Missing/quota-limited model evidence leaves the row in review; it does not silently pass it or assert that it is corrupt. No LLM can overrule a hard arithmetic/schema constraint.",
        "",
        f"The mixed benchmark contains {mixed['rows']:,} rows in disjoint corruption segments, preventing one mutation from erasing another. End-to-end wall time: {number(mixed['wall_seconds'])} seconds; throughput: {number(mixed['throughput_rows_second'],0)} rows/s. Candidate rows: {mixed['candidate_rows']}; model-reviewed: {mixed['reviewed_rows']}; deferred: {mixed['deferred_rows']}. Model review status: {mixed.get('review_status', 'not recorded')}; validation error: {mixed.get('model_error') or 'none recorded'}. Actual model invoice assumed for free-tier run: USD {mixed['llm_invoice_usd']}; projected paid model cost from available real calls: USD {number(mixed.get('projected_paid_usd'),6)}. A deferred candidate is a detection, not a completed adjudication.",
        "",
        "| Mixed corruption | Detected / injected | Recall |",
        "|---|---:|---:|",
    ]
    for row in mixed["scores"]:
        lines.append(
            f"| {row['problem']} | {row['tp']}/{row['positive_rows']} | {pct(row['recall'])} |"
        )
    seconds = 50_000_000 / mixed["throughput_rows_second"]
    lines += [
        "",
        "A null spike concentrated in one small segment can disappear when diluted into a larger agency batch; the mixed result is retained even if it misses. Production aggregation must align with the producer, agency and time window rather than blindly mixing a whole day.",
        "",
        "## Scale design: 50 million rows/day, 120 customers (under two pages)",
        "",
        f"**Capacity is a projection, not a distributed benchmark.** Assume 50 million rows total across 120 customers, not per customer: average {50_000_000/86400:,.1f} rows/s. At the measured mixed throughput, one serial process would need {seconds/3600:.2f} hours/day. The laptop figure excludes source/network/storage, scheduler overhead, cross-batch state and burst load. A tenfold arrival burst is {10*50_000_000/86400:,.1f} rows/s. Partition by customer and producer; size workers from a real burst/load test and leave headroom.",
        "",
        "**Rules:** Define a versioned contract per customer/producer rather than a global 311 schema. Column alias changes are reviewed schema migrations. Hard failures quarantine affected partitions before dashboard publication; missing-but-allowed fields remain null. Compile cheap predicates into vectorized columnar batches. Cache immutable reference relations, and attach contract/source version, row key and observed value to every alert.",
        "",
        "**Statistics:** Maintain agency/producer-specific windows and minimum-support requirements. Use training snapshots plus streaming counts, not a continually retrained baseline that can absorb corruption. Monitor multiple-testing alert volume, seasonal changes and schema drift. For near-duplicates, use keyed time-window state and content hashes; the laptop implementation blocks by agency/problem/address and inspects at most 25 candidates, so it can miss long or cross-batch duplicates. Distributed state retention and late arrivals need explicit policies.",
        "",
        "**LLM:** Keep it out of hard invariants. The supplied evidence does not yet establish a Gemini advantage, so mandatory LLM review is not a justified launch dependency. Use it as an experiment on ambiguous semantic candidates and a blinded sample. Batch and deduplicate repeated narratives, redact sensitive customer content before any production external review, cap tokens/requests per tenant, and queue work during quota outages. The model's text and a human adjudication are separate records.",
        "",
        "**Cost scenario:** A cap of 32 reviewed rows per 1,200 source rows permits up to 1,333,333 reviews/day. If amortized context/input is 500 tokens and output is 30 tokens per reviewed row, at the explicitly configured USD .30/2.50 per million tokens that is USD 300/day for model tokens. These are planning assumptions, not measured Gemini usage. At 120 customers the mean is USD 2.50/customer/day only if volumes are equal. A 0.1% random audit means 50,000 rows/day and USD 11.25/day under the same token assumptions. Real cost must use the recorded request overhead, retries and candidate prevalence.",
        "",
        "**Alert quality:** Route errors, warnings and review candidates differently. Publish dashboards only after hard checks pass; show or hold semantic candidates according to each customer's stated quality SLA. Review examples from both alerted and unalerted rows. Measure true FAR, recall and queue completion against blinded human labels before claiming semantic correctness. Injection recall is useful for regression and can be high for simple templates while real-world recall remains unknown.",
        "",
    ]
    save("RESULTS_B.md", lines)

    rows = {(r["problem"], r["family"]): r for r in b["summary"]}
    choices = [
        (
            "Schema/column contract",
            "schema_change",
            "rule",
            "Missing columns are a contract fact; the statistical family adds no benefit here.",
        ),
        (
            "Numeric type contract",
            "type_change",
            "rule",
            "Reject before numeric conversion can hide a producer type change.",
        ),
        (
            "Timestamp format",
            "date_format",
            "rule",
            "Explicit producer format; an unknown format must be versioned, not guessed.",
        ),
        (
            "Swapped coordinates",
            "coordinates_swapped",
            "rule",
            "Reverse NYC bounds give a concrete explanation; customer-specific geography is required.",
        ),
        (
            "Exact identity",
            "exact_duplicate",
            "rule",
            "Hash/content equality needs no probabilistic judgment.",
        ),
        (
            "Near-duplicate candidate",
            "near_duplicate",
            "rule",
            "Normalized equality covers the measured variants; fuzzy matching adds control alerts without improving recall here. Both remain candidate warnings.",
        ),
        (
            "Agency descriptor-null shift",
            "agency_null_spike",
            "statistical",
            "Support-aware shift catches smaller changes than fixed 10pp increase; batch window matters.",
        ),
        (
            "Negative lifecycle duration",
            "negative_duration",
            "rule",
            "Chronology is an invariant; a learned lower support is unnecessary.",
        ),
        (
            "ZIP/borough compatibility",
            "zip_borough",
            "hybrid",
            "Training relation produces a candidate; unresolved geography is not silently repaired.",
        ),
        (
            "Complaint/descriptor relation",
            "complaint_descriptor",
            "hybrid",
            "Use observed relations to flag candidates; new taxonomy combinations may be legitimate.",
        ),
        (
            "Resolution/status semantics",
            "resolution_status",
            "hybrid",
            "Explicit phrases beat this weak token model on injection; broader semantics remain review work.",
        ),
        (
            "Personal data in text",
            "personal_data",
            "hybrid",
            "Pattern checks plus token-anomaly candidates; contextual names and public agency contacts need review.",
        ),
    ]
    lines = [
        "# Decision matrix",
        "",
        "I made these choices from the same run as the results. They are limited to the observed corpus. `hybrid` means multiple explicit stages; it does not assert that Gemini has already beaten a cheaper check.",
        "",
        "| Component / check | Choice | Measurement | Why / limitation |",
        "|---|---|---|---|",
        f"| A: gross input + clarification gate | rule | {a['parser']['correct']}/{a['parser']['total']} labelled descriptions | Narrow supported grammar; never invents an eligibility fact. |",
        f"| A: tax arithmetic / rebate / surcharge / cess / rounding | rule | {pct(old['rupee_exact_both_regimes'])} of {old['case_count']} cases, 10 identical calls each; median {number(old['latency_ms_median'])}ms | Reconciling clause ledger; official-asset net-income checks {a['official_checks_verified']}/30. |",
        f"| A: rule preparation | hybrid | Codex candidate {pct(compiled['rupee_exact_both_regimes'])} on same fixtures; Gemini compilation separately {a['gemini_compilation']['2024-25']['status']} | Different policy-authoring paths share one fixed interpreter; not independent algorithms. |",
        f"| A: query-time arithmetic experiment | LLM (experimental) | {llm['measured_cases']} synthetic profiles measured, {pct(llm.get('accuracy_including_invalid_outputs'))} both-regime exact | Targeted cohort, including invalid outputs; no measured reason to ship model arithmetic. |",
        f"| A: yearly release gate | rule | {a['migration']['stale_policy_silent_failures_without_guard']} stale-policy silent failures caught; all candidate failures cleared | Pin FY, source and policy hash; test old and new years. |",
    ]
    for label, problem, choice, why in choices:
        rule, stat = rows[problem, "rule"], rows[problem, "statistical"]
        evidence = f"Rule recall/proxy FAR {pct(rule['recall'])}/{pct(rule['control_alert_rate_proxy_far'])}; stat {pct(stat['recall'])}/{pct(stat['control_alert_rate_proxy_far'])}"
        lines.append(f"| B: {label} | {choice} | {evidence} | {why} |")
    lines += [
        f"| B: semantic Gemini review | LLM (experimental) | {b['llm_status']}; {len(b['llm_summary'])}/12 problem cohorts recorded | Bound candidate rows and tokens; retain unresolved status during outages. |",
        f"| B: publication / candidate queue | hybrid | Mixed throughput {number(mixed['throughput_rows_second'],0)} rows/s; {mixed['candidate_rows']} candidates, {mixed['reviewed_rows']} reviewed, {mixed['deferred_rows']} deferred | {'Model response validation failed; deferred candidates are not adjudicated.' if mixed.get('review_status') == 'rejected_output' else 'Deferred candidates are not adjudicated.'} |",
        "",
        "See RESULTS_A.md and RESULTS_B.md for denominators, timing scope, cost assumptions and unverified requirements.",
    ]
    save("DECISION_MATRIX.md", lines)


if __name__ == "__main__":
    render(
        read_json(ROOT / "artifacts/metrics_a.json"), read_json(ROOT / "artifacts/metrics_b.json")
    )
