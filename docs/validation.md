# Validation and release plan

## What was exercised

Run these offline from the root with Python 3.10 or later.

```sh
python3 -B skills/shisaku/scripts/shisaku.py validate
python3 -B -m unittest discover -s tests -v
mkdir -p out
folder=$(mktemp -d out/reading.XXXXXX) &&
  python3 -B skills/shisaku/scripts/shisaku.py report examples/reading/ballots.json --out "$folder" &&
  printf '%s\n' "$folder/report.html"
```

The development preview passed the structural validator and 29 automated tests in Python 3.12. The catalog has 14 perspectives, 115 passage or scholarship records, 90 concepts and 700 prompts. Structural validation cannot establish historical accuracy. Review the [source policy](sources.md).

Two agent-assisted demonstrations exercised the review workflow. A three-seat Japanese quick review used isolated waves, and a two-seat English custom review ran in parallel. Each had a separate source checker. The [English demonstration](../examples/reading/out/report.md) is reproducible from saved ballots. Re-running models may yield different scores. These are fictional briefs. An observed workflow is not evidence that a proposed change benefits people.

## Public installation check

On 2026-12-20, a clean clone of [0260062](https://github.com/nomuman/shisaku/commit/0260062e54058c6d60f43996be8edec96c2c8b27) passed the 29 tests with Python 3.12.16. In a separate empty project with an isolated home directory, we ran the following command with Node.js 24.24.0 and Git 2.56.1.

```sh
npx --yes skills@1.11.0 add nomuman/shisaku --skill shisaku -a codex claude-code opencode -y
```

The installer found one skill. All 110 installed files in `.agents/skills/shisaku` matched the source for Codex and OpenCode. The Claude Code link in `.claude/skills/shisaku` resolved to the same files. The installed validator counted 50 prompts for each of 14 reviewers. Replaying the saved ballots through the link produced identical HTML, Markdown and JSON. This exercise covers file placement and the local scripts. It does not test automatic discovery, model invocation or delegation inside each host.

## Open validation work

- Evaluate the 700 prompts blind, separately from structural checks. Publish error counts, unknowns, translations and the rubric version. Keep test answers out of the answering context.
- Run application and interaction tests for debate, invention, improvement and comparison with new contexts. Include a missing source, a single-context host, changes that score highly but prevent reversal, and interrupted workers.
- Test discovery and explicit invocation in Codex CLI, Claude Code and OpenCode. Record versions, permissions, execution method and failures. Confirm no remote calls from local helpers. Inspect both mobile and print layouts.
- Before accepting a change, run the offline suite, have a reviewer outside the implementation context inspect it, and check for private data. Use local tests to avoid requiring paid CI.

## Benchmark protocol

Use the same target and model for all arms. Fix a total inference budget per task including workers, retrieval, checking and synthesis. Prespecify independent evaluation criteria. Compare a general reviewer, a general multi-agent panel, and SHISAKU. Counterbalance order, strip identifying labels before judging, save neutral results with resource usage, and run repeated trials.

Measure distinct supported findings, false claims, missed critical issues, originality, practical feasibility, time and tokens. Track failures as results. Do not infer product outcomes from reviewer agreement. Publish methodology and counterexamples along with successes. No head-to-head results yet.

## Milestones

| Target | Deliverable |
| --- | --- |
| 0.1 | Two perspectives, sources, independent review |
| 0.2 | Expanded five-seat panel |
| 0.3 | Debate, reevaluation and interactive report |
| 0.4 | Invention, improvement, comparison |
| 0.5 | 14 packs and 700 prompts |
| 0.6 | Published three-arm comparison |
| 1.0 | Verified clean installs on all three hosts and documented limitations |

These are targets, not published versions. Track work in issues grouped by milestone and tag successful releases using semantic versioning.
