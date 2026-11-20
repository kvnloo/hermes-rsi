"""LLM judge for "did the human's follow-up say the agent's last turn fell short?".

Labels live in one JSON file keyed by Turn.key, so re-extraction keeps them and a
rerun only labels what is missing. Batches run through `hermes chat` (the user's own
model and credentials); `--source tool` keeps them out of the session list.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .sources import Turn

RUBRIC = """You label follow-up messages a human sent to a coding agent.
Label 1 (CORRECTION) when the follow-up signals the agent's previous turn fell short:
it failed, is still broken, was wrong, ignored or misread an instruction, did the wrong
thing, stopped early, skipped verification, or the human has to repeat or redirect.
Label 0 for new requests, approvals, go-aheads, follow-up questions that do not imply
failure, thanks, and topic changes.
Each item shows the tail of the AGENT reply and the HUMAN follow-up.
Reply with ONLY a JSON object mapping each item id to 0 or 1, e.g. {"17": 0, "18": 1}."""

BATCH_TIMEOUT_S = 180  # a provider safety refusal can stall a batch; give up and leave it unlabeled


def load(path: Path) -> dict[str, int]:
    return json.loads(path.read_text()) if path.exists() else {}


def _judge(items: list[Turn]) -> dict[str, int] | None:
    body = "\n\n".join(f"### id={i}\nAGENT: {t.reply[-300:]}\nHUMAN: {t.next[:500]}" for i, t in enumerate(items))
    with tempfile.NamedTemporaryFile("w", suffix=".prompt", delete=False) as f:
        f.write(f"{RUBRIC}\n\n{body}")
    try:
        p = subprocess.run(["hermes", "chat", "--query-file", f.name, "--oneshot", "-Q", "--ignore-rules",
                            "-t", "memory", "--max-turns", "1", "--source", "tool"],
                           capture_output=True, text=True, timeout=BATCH_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return None
    finally:
        Path(f.name).unlink(missing_ok=True)
    m = re.search(r"\{[^{}]*\}", p.stdout, re.S)
    if not m:
        return None
    got = {int(k): int(v) for k, v in json.loads(m.group(0)).items()}
    if set(got) != set(range(len(items))):
        return None
    return {items[i].key: v for i, v in got.items()}


def label(turns: list[Turn], path: Path, *, size: int = 60, parallel: int = 8, limit: int | None = None) -> dict:
    labels = load(path)
    todo = [t for t in turns if t.key not in labels]
    batches = [todo[i:i + size] for i in range(0, len(todo), size)][:limit]
    failed = 0
    with ThreadPoolExecutor(parallel) as ex:
        for fut in as_completed([ex.submit(_judge, b) for b in batches]):
            got = fut.result()
            if got is None:
                failed += 1
                continue
            labels.update(got)
            path.write_text(json.dumps(labels))  # checkpoint after every batch: a crash loses one batch at most
    return {"labeled": len(labels), "new_batches": len(batches) - failed, "failed_batches": failed,
            "unlabeled": sum(t.key not in labels for t in turns)}
