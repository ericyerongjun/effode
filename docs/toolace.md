# ToolACE first assistant turns

Use `effode.toolace.first_turns` to study how a method responds to an initial tool-use request. It yields one task per selected conversation for preparation or execution. This is a derived task over public synthetic training data. Choose and describe your own evaluation protocol. ToolACE supplies no official score for this extraction, and models may have seen these records during training.

## Choose a source

- **Hugging Face.** With the optional [dataset reader](data.md) installed, `first_turns()` loads the pinned `train` split when iteration begins. This can download data. The optional `storage` argument configures the reader. Use `effode.toolace.SOURCE` as the experiment source and record any filters separately.
- **Local or custom.** Pass an iterable of records as the first argument. The upstream `data.json` is a JSON array. Use the local reader to open it, including from a ZIP archive. Supply your own source description if the revision, split, or order differs.

The [pinned dataset](https://huggingface.co/datasets/Team-ACE/ToolACE/tree/6bda777c88d21e5a204703c1ee45597a8fa4f734) corresponds to `effode.toolace.REVISION`. The [dataset card](https://huggingface.co/datasets/Team-ACE/ToolACE) lists Apache-2.0. Cite the [ToolACE paper](https://arxiv.org/abs/2409.00920) when using the data.

We compared every streamed row using Hugging Face Datasets 5.2.0 against the pinned local JSON array. Field values and order matched across the full split. Use [the experiment interface](experiments.md) to save the selected population and reuse it across methods.

## Select conversations

Both filters inspect the **whole recorded conversation**. A true value selects matching rows, false selects the complement, and the default `None` leaves that dimension unrestricted. Combining filters takes their intersection. Report these choices because later events can affect which prompts you evaluate.

| Selection | Definition | Rows in the pinned split |
| --- | --- | ---: |
| All | No filters | 11,300 |
| `multi_turn=True` | More than one user message | 509 |
| `has_tool_response=True` | At least one message with role `tool` anywhere | 797 |
| Both true | Both conditions hold | 506 |

A later tool response does not establish that the first reply called a tool or that any call succeeded.

When constructing train and evaluation splits, keep identical inputs together. The pinned split contains 11,297 distinct pairs of system text and first user text across 11,300 rows. Three pairs occur twice. The adapter preserves each source row.

## What the method sees

- `Task.input` contains the original `system` text, including tool descriptions, and a `conversations` list containing only the initial user's `from` and `value`. No later messages or extra annotations are copied. Effode does not execute tool calls.
- `Task.reference` holds the first assistant's original `value` string. Five rows in the pinned split have an empty reference. Decide how to handle these before scoring and report any exclusions.
- `Task.id` uses `toolace:` followed by the zero-based position in the supplied stream **before** the adapter's filters. The source has no row IDs. Preserve the original order and apply any further slicing after extraction to keep IDs comparable. Record the source revision alongside IDs.
