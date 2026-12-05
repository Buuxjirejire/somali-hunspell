# Open Somali spelling dictionary (Hunspell), version 0.2.0

An open spelling dictionary for Somali (af-Soomaali), usable today in LibreOffice and in any
software that reads Hunspell dictionaries (Firefox, Thunderbird, macOS, Linux, OnlyOffice).
It is the first building block of an open Somali spelling and grammar checker developed by
InnoVAI Djibouti (Dr Houssein Ahmed Assoweh) for all Somali speakers.

Also available on Hugging Face: https://huggingface.co/datasets/Buux/somali-hunspell

## What is in this repository

| Path | Content |
|---|---|
| `dist/so_SO.aff`, `dist/so_SO.dic` | Hunspell dictionary: affix rules and 318,858 entries |
| [`dict-so-innovai-0.2.0.oxt`](https://huggingface.co/datasets/Buux/somali-hunspell/resolve/main/dist/dict-so-innovai-0.2.0.oxt) | LibreOffice extension (same dictionary), hosted on Hugging Face |
| `scripts/` | Python scripts that build and evaluate the dictionary |
| `evaluation/jeu-fautes.tsv` | frozen test set of 1,000 simulated misspellings (misspelling → correct form) |
| `evaluation/evaluation.json` | v0.2 evaluation results |
| `review/relecture-500.tsv` | 500 generated forms awaiting judgement by native speakers |
| `docs/rapport-01-regles-affixes-fr.pdf` | technical report on the affix rules (in French) |

## How it was built

- **Lexicon.** Word frequencies were computed on about 607 million words of cleaned Somali text
  (the corpus of the Somali GPT research project). Somali Wikipedia was held out for evaluation.
  Forms were kept by frequency and by number of sources, then filtered by Somali phonotactics,
  an English stop list and a "misspelled variant" ratio. No corpus text is redistributed: only
  the word list.
- **Morphology.** Sixteen inflection classes (definite article, possessives, plurals, three verb
  conjugations) and the clitics *-na* and *-se* were induced from corpus evidence and encoded as
  Hunspell affix rules. 14,551 bases are inflected; the dictionary accepts 829,346 forms
  without clitics.
- **Suggestions.** Replacement rules target the most common Somali spelling errors: vowel
  length (*a/aa*), consonant gemination (*d/dd*), digraphs (*dh, kh, sh*), pharyngeals and the
  glottal stop.

## Results (version 0.2.0, 30 October 2026)

| Measure | Value |
|---|---|
| Words of Somali Wikipedia recognised (1,565,026 running words, held out) | 94.1 % |
| ... excluding words containing *p, v, z* (mostly foreign) | 95.3 % |
| Simulated non-words wrongly accepted (out of 1,000) | 13, of which 7 are real errors |
| Correct form as first suggestion | 65.8 % |
| Correct form among the first five suggestions | 91.7 % |

## Install

- **LibreOffice:** download [`dict-so-innovai-0.2.0.oxt`](https://huggingface.co/datasets/Buux/somali-hunspell/resolve/main/dist/dict-so-innovai-0.2.0.oxt), then Tools → Extension Manager → Add, restart, then
  set the language to Somali (Tools → Language, or the status bar).
- **macOS (Pages, TextEdit, Mail):** copy `so_SO.aff` and `so_SO.dic` into `~/Library/Spelling/`.
- **Command line:** `hunspell -d dist/so_SO file.txt`

## Limits and next steps

- Irregular verbs (*yidhi, yimid*), plural formation from the singular and derivation
  (*-nimo, -tooyo*) are not yet covered by rules.
- 276,323 generated forms were never seen in the corpus; their precision has not been measured.
  Native speakers are invited to judge the 500-form sample in `review/`.
- The spelling norm follows the dominant usage of written Somali on the web; normative choices
  (for example *wadanka* vs *waddanka*) are still open.
- Planned: native review, irregular forms, a grammar module (LanguageTool) and add-ins for Word
  and other office suites.

## Licence

Triple licence, at the user's choice: Mozilla Public License 2.0, GNU LGPL 3.0 or later, or
GNU GPL 3.0 or later (the scheme used by the Mozilla and LibreOffice dictionaries). See
`LICENSE.md`.

## Contributing

Corrections from Somali speakers are the most valuable contribution: open an issue on this
repository with the word, the context and the correct spelling.
