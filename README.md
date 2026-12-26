# SHISAKU

[日本語](README.ja.md) · [Read the review](examples/reading/out/report.md) · [See the ballots](examples/reading/ballots.json)

**Should five minutes on a page count as finishing it?**

The timer rings with two paragraphs left. Going back reopens the page, but the app still says “read”. In the [sample review](examples/reading/out/report.md), one reviewer asks what the timer actually measured. The other asks what the reader can still do after an interruption.

SHISAKU uses ideas from philosophers and artists to examine product decisions. Reviewers cite specific sources, question each other's conclusions and suggest an experiment. The offline tools turn their ballots into [HTML](examples/reading/out/report.html), [Markdown](examples/reading/out/report.md) and [JSON](examples/reading/out/report.json).

## What if one reviewer had missed the meeting?

```sh
python3 -B skills/shisaku/scripts/shisaku.py stress examples/reading/ballots.json
```

Try this from the repository root with Python 3.10+. In the reading example, losing either ballot leaves no majority. The widest split is **Coherence**, 0 vs 4 out of 15. Interrupt a reader with two paragraphs left. Ask what the app recorded and what they believe it recorded. The mismatch gives both reviewers something to test.

Use your own raw ballots to check whether the decision depends on one voice. Each `without` row withholds one valid vote, keeping the original panel size and critical issues. A null score means no majority. `target_met` uses the unrounded median. `widest` compares the spread as a fraction of each axis maximum, ignoring unobserved marks. Without a majority, both lists stay empty. The command writes no files. Keep every vote in the actual decision.

### A perfect median can still hide an unexamined question

In the reading example, `coverage_gaps` shows zero valid marks for Originality and one for Well-being. What would readers gain over an ordinary bookmark? Compare the two before claiming novelty.

`assessed` counts valid marks including zero. `needed` tells you how many more assessments would cover a majority of the original panel. Run `python3 -B skills/shisaku/scripts/shisaku.py report new.json --before old.json --out results` in a fresh output directory. In `results/report.json`, `paired_gaps` checks only qualifying pairs that assessed the criterion on both versions. A null list indicates no quorum. An empty list means every criterion had majority coverage. Coverage says nothing about agreement. Scores and verdicts stay unchanged.

## Try it

Install SHISAKU in an agent environment with skills and subagents.

```sh
npx skills add nomuman/shisaku --skill shisaku
```

For manual installation, copy **all** of [skills/shisaku](skills/shisaku) into your agent's skill directory. The scoring tools require Python 3.10+ and use the standard library. They do not contact any server. Installation and the host agent may use the network. Model costs and privacy depend on your provider.

| Host | Example |
| --- | --- |
| Codex CLI / IDE | `$shisaku review --quick Review this onboarding screenshot.` |
| Claude Code | `/shisaku invent --pick kukai,sato Find two ways to teach rhythm without notation.` |
| OpenCode | `@shisaku compare Compare these two plans for first-time readers.` |

## Open the reading example

Open [report.html](examples/reading/out/report.html) from your local copy. To recalculate the scores from the saved ballots, run these commands in the repository root.

```sh
mkdir -p out
folder=$(mktemp -d out/reading.XXXXXX) &&
  python3 -B skills/shisaku/scripts/shisaku.py report examples/reading/ballots.json --out "$folder" &&
  printf '%s\n' "$folder/report.html"
```

Open the HTML path printed by the command. Choose **Reviewers** for the findings and **Evidence and scores** for sources and the scoring breakdown. Sorting the table changes the reading order. Printing includes every review and its evidence. A fresh review requires a host agent.

## Four operations

- **review** identifies a supported critique and a way to test it.
- **invent** creates independent ideas and a hybrid, then assigns fresh evaluators.
- **compare** uses the same panel and only the criteria shared between alternatives.
- **improve** changes only an explicitly authorized target. The default limit is three revisions with separate evaluation. A critical issue prevents the target from being met.

Quick uses three reviewers and no debate. Standard uses five with one round. Deep uses all fourteen with two rounds. Pick specific reviewers for a custom panel. A host may have to dispatch isolated waves. Single-context simulations get reference scores only.

### Fourteen perspectives

Spinoza, Descartes, Kūkai, Masahiko Sato, Nietzsche, Aristotle, Kant, Socrates, Heidegger, Wittgenstein, Foucault, Laozi, Dewey and Merleau-Ponty. The [packs](skills/shisaku/references/reviewers) contain original study notes, methods and rubrics. Names identify intellectual sources. Contemporary applications belong to SHISAKU. No endorsement is implied.

### How to read a score

Seven [common axes](skills/shisaku/references/anchors.md) carry 100 possible points. Unobserved axes are excluded. Below 70% coverage, a ballot becomes a reference. A strict majority of selected reviewers must have independent, source-checked, eligible ballots. Their median is the overall score. Each reviewer's own rubric is shown separately. A dissenting view can matter more than the median.

## Status and contribution

Development preview. The catalog contains 700 evaluation prompts with grading guidance. Their presence does not demonstrate interpretive accuracy. The public example is a fictional brief. No measured superiority over other methods or cross-host certification is claimed.

- [Validation, release criteria and benchmark](docs/validation.md)
- [Source policy](docs/sources.md)
- [Contribute a perspective](skills/shisaku/references/contributing.md)
- [MIT license](LICENSE) for original code and authored content. Linked sources retain their own terms.
