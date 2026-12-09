"""First assistant turns from the ToolACE training conversations."""

from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from .data import read_huggingface
from .experiment import Task
from .storage import Storage

REVISION = "6bda777c88d21e5a204703c1ee45597a8fa4f734"
SOURCE = f"Team-ACE/ToolACE@{REVISION} (train)"


def first_turns(
    records: Iterable[Mapping[str, Any]] | None = None,
    *,
    multi_turn: bool | None = None,
    has_tool_response: bool | None = None,
    storage: Storage | None = None,
) -> Iterator[Task]:
    """Yield one task per selected conversation, in the supplied source order.

    Omit records to load the pinned Team-ACE/ToolACE train split. Filters inspect
    the full conversation for multiple user messages or any tool response.
    Only the system text and first user message reach the method. The reference
    is the original first assistant string, including empty strings.
    """
    if records is None:
        records = read_huggingface(
            "Team-ACE/ToolACE", split="train", revision=REVISION, storage=storage
        )
    elif storage is not None:
        raise ValueError("With supplied records, configure storage on the reader")

    for index, row in enumerate(records):
        task_id = f"toolace:{index}"
        try:
            system = row["system"]
            messages = row["conversations"]
            roles = [message["from"] for message in messages]
            user = messages[0]["value"]
            reference = messages[1]["value"]
        except (KeyError, TypeError, IndexError) as exc:
            raise ValueError(f"{task_id} has an incomplete conversation") from exc
        if roles[:2] != ["user", "assistant"] or not all(
            isinstance(value, str) for value in (system, user, reference)
        ):
            raise ValueError(f"{task_id} requires system, user and assistant text")
        if multi_turn is not None and (roles.count("user") > 1) != multi_turn:
            continue
        if has_tool_response is not None and ("tool" in roles) != has_tool_response:
            continue

        # Project only the visible fields, even when a local copy adds annotations.
        yield Task(
            id=task_id,
            input={
                "system": system,
                "conversations": [{"from": "user", "value": user}],
            },
            reference=reference,
        )
