# Add a perspective

Use a branch and the generator `python3 -B scripts/new_reviewer.py slug /path/to/new-directory` in an editable development copy. Write original material in English and Japanese. Replace all placeholders. Put the result in references/reviewers/slug. The loader discovers the directory automatically. Add localized names in NAMES in scripts/catalog.py. Keep the core Deep list at 14 in this version. A new perspective can be selected by name in Custom.

1. profile.md — identify the person, period, changing positions, source status and interpretive limits. Avoid claims about present-day preferences.
2. methodology.md — link questions to texts. Distinguish authorial statements from modern application. Use one worked example and a boundary case.
3. challenges.md — give a principled objection, steelman an opposing view, specify evidence that would change the assessment.
4. sources.json — record at least three specific passages, edition, locator, stable URL, original paraphrase and A/B/C class. Respect the terms of the particular edition. Do not copy copyrighted editions into the pack.
5. concepts.json — give native terms, aliases, source IDs, connections and careful glosses.
6. rubric.json — use testable, distinct criteria totaling 100. Mark extensions as SHISAKU's operationalization.
7. evals.json — provide at least 50 distinct, answerable cases. Include specific source checks, adversarial attributions, misuse, practical application and paired language cases.

## Verification

Run `python3 -B scripts/shisaku.py validate slug`. This checks structure, not fidelity. Deliver `python3 -B scripts/shisaku.py exam slug` to an isolated answering process that cannot see the answer key. Give that process only the intended source and method files. Independently grade using `exam slug --key` after answers are frozen. Record who verified what, uncertain readings and failures. For translations judge equivalent claims, not matching word choice. Correct errors by a proposed patch, rerun the unchanged tests, then require separate review before adoption. Do not automatically overwrite criteria.

## Compare methods

Freeze public briefs, goals, model version, budget, language and evaluation criteria. Run a single general reviewer, a general panel, and SHISAKU. Include all verification and coordination costs. Blind evaluators to the method and randomize output order. Deduplicate issues by user consequence, count supported issues, false claims and missing risks, and rate feasibility and novelty separately. Report variance over repeated runs, time and tokens or measured cost, including losses. Never use a method's own self-rating to rank methods.
