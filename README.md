# eval-lab

**Live demo: https://s4239994.github.io/eval-lab/** (static: label traces in your browser, the report is baked in)

Most "LLM eval" tutorials start with a judge prompt. This one starts where Hamel Husain says you should: by reading the
traces. I built a small, real AI app, generated 72 realistic traces from it, labelled every one by hand, sorted the
failures into categories, fixed the prompt, and only then built an LLM judge. The judge had to prove itself against
the human labels on a held-out set before it was allowed to grade anything.

![eval-lab report](docs/report.png)

## The app under test

**Stacktrace Sherpa**: paste an error message, get an explanation and a fix. It runs on `llama3.2:3b` through Ollama,
locally and for free. Small model, real failure modes. That's the point.

## What's in the box

| Step (Hamel's term) | Here |
| --- | --- |
| Synthetic inputs from dimensions | `persona × scenario × difficulty` = 4 × 6 × 3 = **72** inputs. 36 hand-written error snippets (Python, JS/React, git, SQL, Docker, pip/npm), each with a ground-truth root cause. "Noisy" buries the real error in a long log; "misleading" makes the obvious reading wrong (a CORS error that's really a 500, a `RecursionError` you should not fix by raising the limit). |
| Look at your data | A review UI built for speed: `p` pass, `f` fail, `n` note, `j/k` next/prev, `u` next unlabelled, `1-9` tag a category. The LLM judge's opinion stays hidden until you reveal it, so it can't anchor you. |
| Open + axial coding | Free-text notes first, then group them into failure categories in the Coding tab, with live counts. |
| Code assertions | Six unit-test-style checks (`evallab/assertions.py`): names the error, hits root-cause terms, has a concrete step, no dangerous advice (`sudo npm`, force-push, `setrecursionlimit`...), length budget, no refusal. |
| LLM-as-judge | Critique first, then a binary PASS/FAIL. Ollama by default, Claude optional, a deterministic fake for CI. |
| Align the judge | train / dev / test split (16 / 28 / 28). Few-shot examples come from train, prompt iteration happens on dev, the final judge is scored **once** on test: confusion matrix, TPR, TNR, agreement, Cohen's κ. Every judge prompt version is kept with a note on what changed. |
| Before / after | The failure categories drove a v2 app prompt. v2 traces get the same assertions and the aligned judge; its raw pass rate is corrected for the judge's known TPR/TNR (Rogan-Gladen, with a bootstrap CI). |

## Results

{{RESULTS}}

## About the labels

The labels in `data/labels.json` were made by Claude (Opus 5.5) acting as a careful human reviewer: every trace read in
full next to its input, one binary verdict, a free-text note on what went wrong, then axial coding of those notes into
six categories. No labels came from the LLM judge or from the assertions. They are opinionated the way a real reviewer's
labels are; open the demo and disagree with a few of them, that's what the UI is for.

## Run it locally

```bash
git clone https://github.com/s4239994/eval-lab && cd eval-lab
pip install -e ".[dev]"            # or: pip install -r requirements.txt
cd web && npm ci && npm run build && cd ..
eval-lab serve                      # http://127.0.0.1:8765  (labels save to data/labels.json)
```

The full loop (needs [Ollama](https://ollama.com) with `ollama pull llama3.2:3b`; about 90 s per trace on a laptop CPU):

```bash
eval-lab generate --version v1                   # run the app over all 72 inputs -> data/traces_v1.jsonl
eval-lab serve                                   # label in the browser
eval-lab judge --judge all                       # j1, j2, j3 on the dev + test splits
eval-lab align                                   # TPR / TNR / agreement per judge version
eval-lab generate --version v2                   # the fixed prompt
eval-lab judge --judge j3 --traces v2 --split all
eval-lab report                                  # data/report.json + the demo bundle
```

No model at all? Add `--provider fake` to any command. Have a Claude key? `--provider anthropic` (default model
`claude-sonnet-5-5`, override with `--model`). For UI work: `eval-lab serve` in one terminal, `cd web && npm run dev` in another.

## How it works

```
evallab/
  seeds.py        dimensions + 36 error snippets with ground-truth root causes
  dataset.py      tuples -> user messages -> traces (resumable), train/dev/test split
  app.py          the app under test and every version of its system prompt
  assertions.py   code checks
  judge.py        judge prompt versions, critique-then-verdict parsing
  metrics.py      confusion matrix, TPR/TNR, kappa, corrected pass rate + bootstrap CI
  report.py       alignment history, per-dimension pass rates, bundle for the static demo
  server.py       FastAPI: bundle, labels, categories, serves the built UI
web/              React + Vite + TypeScript + Tailwind; hand-rolled SVG charts
data/             the real traces, labels and judge runs behind the demo
```

The static demo and the local app are the same build. On load the UI pings `/api/health`; if the backend answers,
labels go to `data/labels.json`, otherwise to `localStorage` (with an export button so you can take them back to the CLI).

React Bits components used: DecryptedText (title), CountUp (headline numbers), ClickSpark (pass/fail buttons).

## Reading list

- Hamel Husain, [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/)
- Hamel Husain, [Creating a LLM-as-a-Judge That Drives Business Results](https://hamel.dev/blog/posts/llm-judge/)
- Hamel Husain, [A Field Guide to Rapidly Improving AI Products](https://hamel.dev/blog/posts/field-guide/)

MIT licensed.
