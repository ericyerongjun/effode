# BFCL V4 function-call evaluation

Use `effode.bfcl` for the **full 400-task simple_python category**. Effode exchanges files with the [Berkeley Function Calling Leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html) evaluator. The upstream model handler parses calls and grades them. A category accuracy alone does not establish an overall leaderboard result.

## Prepare inputs

Download the [pinned question file](https://raw.githubusercontent.com/ShishirPatil/gorilla/f7cf7359b7ac615a0b294831c5ba2bc95ee4a000/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_simple_python.json) or use the matching file from the evaluator distribution. No repository clone is required.

`simple_python(path)` returns tasks for [preparation or execution](experiments.md). The input retains the upstream `question` and `function` fields. References stay with the external grader. Record `effode.bfcl.REVISION`, the method, and the handler mode. Keep each raw response in the representation expected by that handler. A prompt response and a native tool call may need different parsers.

## Exchange predictions with the grader

1. Use a fresh project directory. Choose the registered BFCL model key matching the response format. Its directory name replaces slashes with underscores. Disclose adaptations when using a compatible handler for a different method.
2. Call `export_simple_python(predictions, output=path)` on the effode prediction file. Set the destination to `result/MODEL_DIRECTORY/non_live/BFCL_v4_simple_python_result.json` under the project root. The adapter requires every ID exactly once and preserves the prediction as the native `result` value. Keep malformed responses for the upstream parser. Already have native BFCL results? Stage those directly.
3. Run the separately installed upstream evaluator in an isolated worker. The [leaderboard pin](https://github.com/ShishirPatil/gorilla/tree/f7cf7359b7ac615a0b294831c5ba2bc95ee4a000/berkeley-function-call-leaderboard) corresponds to `bfcl-eval==2025.12.17`. Set `BFCL_PROJECT_ROOT` to the absolute project directory before starting the worker. Use `bfcl evaluate --model MODEL_KEY --test-category simple_python`. Keep the native result, score, grader version, and logs together.
4. Call `read_simple_python_score(path, label=method_name)` on `score/MODEL_DIRECTORY/non_live/BFCL_v4_simple_python_score.json`. Pass its `measurement` to [reporting](reporting.md) or use `outcomes.items()` for [paired comparisons](evaluation.md).

**Isolate the grader.** The pinned [Python decoder](https://github.com/ShishirPatil/gorilla/blob/f7cf7359b7ac615a0b294831c5ba2bc95ee4a000/berkeley-function-call-leaderboard/bfcl_eval/model_handler/utils.py#L327-L360) can evaluate generated expressions. Treat outputs as untrusted code. Use a disposable worker with networking disabled, no personal files or credentials, and a writable job directory. Check for environment files. A separate Python environment handles dependency conflicts but provides no security isolation. Effode never launches this grader during import, export, or score reading.

## Interpret the evidence

The native file has a summary followed by **failures only**. The reader checks unique category IDs and consistency between failure records, counts, and accuracy. It infers success for remaining IDs under the full-category protocol. Partial runs are unsupported. A score file cannot establish which inputs were used or authenticate its origin. Preserve its associated predictions and distinguish imported historical measurements from fresh grading.

Keep native score files private when they contain protected answers. Share permitted summaries and derived outcomes.

## Verification against archived predictions

We exported saved predictions from the [16 December 2025 archive](https://github.com/HuanzhiMao/BFCL-Result/tree/cadd76a8dc62984e7bf15ecaf358f070bae745cc/2025-12-16) through effode, graded those exports with the unmodified pinned evaluator, and imported the fresh and archived score files. Both summaries and every failure record matched. No new model responses were generated.

| Registered handler | Correct | Failed | Category accuracy |
| --- | ---: | ---: | ---: |
| `gpt-4.1-mini-2025-04-14` | 367 | 33 | 91.75% |
| `gpt-4.1-mini-2025-04-14-FC` | 364 | 36 | 91.00% |

The check used CPython 3.11.18 on macOS arm64, `bfcl-eval==2025.12.17`, and binary dependencies resolved with uv's `--exclude-newer 2026-01-15`. Grading ran offline with a dummy client key and no provider access. Other handlers, versions, and categories remain unverified.
