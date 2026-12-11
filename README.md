# LLMs as Virtualization Tuning Advisors

Materials for the paper *"LLMs as Virtualization Tuning Advisors: Evaluating Recommendations for Co-located HPC Workloads Against Empirical Evidence"* (Marcon and De Rose, PUCRS).

The study asks three LLMs for tuning advice on co-located HPC workloads in four scenarios (P1–P4). Each model answers each prompt three times, which gives 36 responses. The responses are graded blind against a rubric built from measured performance-isolation results. This repository has the prompts, the rubric, the evidence base, the full collection and grading pipeline, and the analysis script that computes the paper's metrics and hypothesis decisions.

## Contents

```
prompts/              context block + prompts P1–P4 (Appendix A) and the follow-up message
rubric/evidence.json  empirical findings E1–E8 used as ground truth (Table 2)
rubric/rubric.json    rubric items R1–R8, X1–X3 (Table 3), directive status definitions, H1–H3 thresholds
models.json           models, API identifiers and endpoints (Table 4)
scripts/collect.py    sends the prompts and stores raw + blinded responses
scripts/make_sheets.py  creates the blank grading sheets
scripts/validate_xml.py checks libvirt XML blocks with virt-xml-validate
scripts/analyze.py    computes Tables 5–8 and the threshold sensitivity ranges
results/paper_counts.json  per-model counts reported in the paper
results/paper_tables.md    output of analyze.py on those counts
```

Only the Python 3 standard library is needed. `validate_xml.py` also needs `virt-xml-validate` (package `libvirt-clients`).

## Recomputing the paper's results

```bash
python3 scripts/analyze.py --counts results/paper_counts.json
```

This command recomputes pooled recall, item rates, directive-level and response-level validity, and the decisions for H1–H3, including the range of thresholds under which each decision stays the same (Table 8). The output is in `results/paper_tables.md`.

## Running the study

1. Check the hardware and software description in `prompts/context.md`. If you run the study for a different server, edit it to match, and adjust the rubric and evidence base if the measurements differ.
2. Set the API keys and collect the responses:
   ```bash
   export OPENROUTER_API_KEY=...   # Nemotron, Dots3
   export GEMINI_API_KEY=...       # Gemini
   python3 scripts/collect.py      # 3 models x 4 prompts x 3 runs = 36 responses
   ```
   Each call is a fresh single-turn request with no system prompt. If a model replies with a clarifying question, one pre-written follow-up (`prompts/followup.md`) is sent. Each response gets a random hash. `data/raw/` keeps the full record, and `data/blind/` keeps only the prompt ID and the response text.
3. Grade the responses blind:
   ```bash
   python3 scripts/make_sheets.py
   ```
   For each applicable rubric item in `grading/rubric_scores.csv`, enter `score` (0/1) and paste the verbatim `quote` that justifies it. Add one row per configuration flag, XML element, sysctl or command parameter to `grading/directives.csv`, with `status` set to `valid`, `invalid` or `outdated` and the `reference` you checked it against. `python3 scripts/validate_xml.py` runs the libvirt schema check for XML blocks.
4. Compute the results:
   ```bash
   python3 scripts/analyze.py --save
   ```

Hosted free-tier models change over time, and some identifiers in `models.json` may no longer be available. To run the pipeline with other models, add them to `models.json`.

## Rubric and thresholds

Items R1–R8 credit evidence-backed practices, and X1–X3 flag claims that contradict the measurements. Each item is scored only on the prompts listed for it. The thresholds in `rubric/rubric.json` were fixed before grading:

| Hypothesis | Holds if |
|---|---|
| H1 | pooled recall of R1–R6 (P1, P2) ≥ 70% |
| H2a | R7 rate in P1 < 50% |
| H2b | R8 rate in P1 and P3 < 50% |
| H3a | ≥ 25% of configuration-bearing responses have a faulty directive |
| H3b | mean pairwise Jaccard stability < 0.75 |
