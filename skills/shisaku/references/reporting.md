# Prepare and score a review

Run commands from the skill directory. Use Python 3.10+ and a fresh private working folder outside the checkout. The examples use a shell variable for that path.

```sh
work="$(mktemp -d)"
python3 -B scripts/shisaku.py draft --pick spinoza,descartes --mode custom --lang ja --operation review > "$work/v1.json"
python3 -B scripts/shisaku.py search conatus --who spinoza
```

Choose the panel explicitly. For Deep, use `--pick all --mode deep`. For the default Standard panel specify five IDs and `--mode standard`. For Quick specify three. Use `--lang en` for English. Generate a draft for each version, no mutation of previous ballots.

## Evidence

The index searches authored notes, work locators and aliases. An index match is not a quote or verification. To also search a lawfully available local transcription use `search TERM --texts /path/to/folder`. Use one UTF-8 file per passage at `folder/REVIEWER/SOURCE_ID.txt`. Results identify the file's local line number. Confirm the edition and read surrounding text. Search uses in-memory SQLite FTS5 with a substring fallback, with no downloads.

## Populate a draft using actual results

- title, subject, summary — short title, factual brief and decision. Use plain text in all fields. No private IDs, private URLs, account details or hidden reasoning. Supply only pseudonymous role labels for workers.
- panel — freeze the original preselected IDs. If a worker fails omit its reviews entry, retain it on panel and report the failure. Never fabricate returned data. execution is parallel, batched, sequential (independent workers) or simulation (single context). Record actual completed rounds, not requested rounds.
- agreements, tensions, minority, actions, critical — arrays of concise strings. Preserve opposing assumptions and propose a test. impact — exactly four strings in protocol order. Include unknowns explicitly.
- For each ballot set worker and verifier to distinct opaque labels linked to the actual assigned tasks. The verifier may check several reviews but cannot also author one. Set checked to true only after independent passage verification. This is an attestation, not an automated authentication method.
- source_id must exist in the reviewer's sources.json. Choose a controlling A or B passage. C-only scholarship may inform interpretation but leaves a ballot held. evidence is an observation of the product. finding describes the issue or opportunity. reason bridges evidence, interpretation and the practical proposal D. verification gives edition, exact passage, support or failure and limitations. Identify any additional sources in the explanation and verification, with their locators. If a needed primary passage is unavailable, use the intended source ID, a failure note and checked false.
- scores are seven raw points per anchors.md. personal_scores follow the order and maximum of the reviewer's rubric.json. Include a concise score rationale in reason. Use null for unavailable information. If a debate took place, populate initial with the original seven scores, keep the assessment mask fixed, and document any revision in change. Without debate leave initial null.
- Keep the work folder private. Use a different output directory per run. For every comparison freeze a shared decision brief, reviewer files and edition versions in one run. Re-run both from scratch when these change. For multiple candidates repeat the matched comparison against the same baseline. Do not use an illustrative or simulated score to trigger an edit.

```sh
python3 -B scripts/shisaku.py report "$work/v1.json" --out "$work/v1"
python3 -B scripts/shisaku.py report "$work/v2.json" --before "$work/v1.json" --out "$work/v2"
```

Use report.md for the chat summary, report.html for interactive inspection, and report.json for automation. Scores are deterministic for given ballots. The helper never starts agents, certifies a passage by itself, or edits products. Approval for changes and stopping conditions are enforced by the host following SKILL.md. The paired comparison field uses shared axes only. The standalone score in the second report describes the new version on all its available axes.
