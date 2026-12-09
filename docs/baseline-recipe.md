# The common baseline recipe

**Draft 1 for review.** [Schema](../src/effode/schemas/baseline-recipe.draft-1.schema.json) · [Verification protocol](reproduction.md)

A researcher should be able to select a baseline by name and apply it to a task. Someone investigating a paper should be able to start with the PDF. The planned resolver generates the recipe. Only people contributing a method or inspecting a disputed detail should need to read it.

The proposed workflow accepts a paper or a catalog method, resolves dependencies, shows material ambiguities and costs, and returns an inspectable finding with rerun instructions. The general execution workflow is under development.

## Available now

Use `effode recipe validate FILE` or `effode.recipes.inspect_recipe(path, verify_files=False)`. Both validate a draft declaration without running a method, importing its code, fetching source, or applying patches. The result identifies the method, version, origin, SHA-256 of the exact declaration bytes, and number of files checked. Pass `--json` for structured CLI output.

The declaration must be a regular UTF-8 JSON file, at most 4 MiB. Duplicate keys, non-finite numbers, unsupported versions, and schema errors are rejected. A successful declaration check does not establish that its sources exist.

With `--verify-files` or `verify_files=True`, effode checks the source and each listed patch against its digest. This requires POSIX descriptor-relative file access. Each location must reference a regular file beneath the declaration directory using a relative path with no symlinks or parent traversal. A matching digest establishes agreement with that declaration only. Verify the declaration’s origin separately.

Python callers receive a frozen `RecipeInfo` with `id`, `version`, `origin`, `digest`, and `verified_files`. Invalid inputs raise `ValueError`. Filesystem failures raise `OSError`.

## Five records with different lifetimes

| Record | Created by | Contents |
| --- | --- | --- |
| Method recipe | Contributor or paper engine | How to obtain and invoke one implementation and interpret its outputs |
| Claim | Paper reader with source verification | Exact assertion, variant, comparator, evidence required, paper version and location, published values |
| Task binding | Task adapter and researcher settings | Inputs, preprocessing, protocol, method parameters, comparator, metrics, trial policy, and a decision rule set before results |
| Execution lock | Effode resolver | Concrete source and patch hashes, environment, input IDs and hashes, runtime settings, commands, budgets, seeds, scorer digests, and any unresolved limits |
| Evidence and finding | Effode execution and evaluation | Raw outputs, trial ledger, deviations, checks, uncertainty, claim outcome, review history, and a link to the lock |

A recipe can serve many tasks and papers. Keep published target numbers and private references outside the method’s inputs. Freeze a fresh binding for a new task. Never overwrite the original evidence.

## Draft 1 method contract

The [JSON Schema](../src/effode/schemas/baseline-recipe.draft-1.schema.json) describes the portable method declaration. A generated draft with unresolved source or interface details stays in the planning record until it can satisfy this contract.

| Required field | Meaning |
| --- | --- |
| `schema_version` | Literal `draft-1`. Reject unsupported versions explicitly. |
| `id`, `version` | Namespaced method identifier and release label. Resolve to an immutable recipe digest before execution. |
| `source` | Origin, location, and SHA-256 of the exact source payload. Optional ordered patches each carry their own digest and rationale. Record any original upstream revision in the lock. |
| `runtime` | Runtime requirement or environment reference. The resolver must produce an exact environment description and identify any unpinnable external services. |
| `entrypoint` | Argument vector inside the selected worker. Never interpret a catalog command as a shell expression. |
| `inputs`, `outputs` | Versioned interface identifiers. Resolve their semantics and validate payloads before use. |

Optional `defaults`, `requirements`, and `checks` describe method parameters, resource prerequisites, and expected behavior. Free-text checks guide reviewers. Only executed checks with recorded evidence count as passed. A valid schema alone grants no permission to execute code or certify results.

Resolve relative source locations against the recipe directory. Verify exact bytes before use. For multi-file sources, pin the archive or a canonical file manifest and verify its members. Record patch order and resulting source digest. Separate machine paths and secrets from scientific identifiers. A moving catalog alias may help discovery, but reruns resolve the saved digest.

The first draft describes an invocation boundary. A complex method can use a pinned worker adapter with several stages. Its execution lock records the stage graph and actual commands, including build, training, and inference when applicable. Keep a scorer independent of the method. A trusted protocol adapter may also capture the released scorer’s result for comparison.

## How to contribute a baseline

Start with a callable or worker command, tested input and output contracts, and source attribution. The planned authoring tool should infer straightforward fields and identify unresolved ones. Test the behavior, bind a task, then publish the method and any permitted evidence separately. An independent rerun can increase confidence in a specific result. It cannot confer universal correctness on the recipe.

Before freezing a stable schema, test this contract with a single-turn scorer, a stateful agent, a training workflow, and a non-ML workload. Check that each can be invoked, resumed, and adapted without placing domain-specific fields in the common interface.
