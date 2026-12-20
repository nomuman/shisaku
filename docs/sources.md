# Source policy

Original software, evaluation questions and authored review methods are provided under [MIT](../LICENSE). The referenced books, transcriptions, websites, scans and translations have their own terms. This distribution provides bibliography, locators, short original study notes, related concepts and test questions. It does not bundle complete third-party books, translations or a private corpus.

A is attributed writing or speech, B is mediated testimony or disputed authorship, C is scholarship, D is an applied interpretation. A reader must be able to locate each premise independently. C alone cannot support a counted ballot. Neither the presence of a source ID nor its URL certifies that a worker read the text.

## Local material

Organize lawfully available UTF-8 text by reviewer and source ID as described in the [reporting guide](../skills/shisaku/references/reporting.md). Keep local texts outside public version control. The local search indexes passages and notes in memory with SQLite FTS5, falling back to substring matching. Always read context around a match. No external retrieval happens in Python.

If adding texts to a future distribution, check the work, edition, transcription and translation separately. Record provenance, terms, credits and edits for each. For example, check [French Wikisource](https://fr.wikisource.org/wiki/Aide:Droit_d%27auteur) and the [SAT terms](https://21dzk.l.u-tokyo.ac.jp/SAT/termsofuse.html) directly. Keep restricted material out of public packs.

## Corrections

Report the reviewer ID, passage, edition, disputed interpretation and a counterexample. Remove personal or confidential data. Include a regression case in a proposed correction and obtain independent review.
