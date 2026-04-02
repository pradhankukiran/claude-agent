"""GAIA benchmark evaluation runner.

Loads the GAIA dev set from HuggingFace, runs each task through the Claude agent,
extracts the final answer, and scores with exact-match normalization.

Usage:
    uv run python -m eval.gaia                     # run all dev tasks
    uv run python -m eval.gaia --level 1           # only level 1
    uv run python -m eval.gaia --limit 10          # first 10 tasks
    uv run python -m eval.gaia --task-id <id>      # single task
    uv run python -m eval.gaia --resume results.jsonl  # resume from checkpoint
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path

from rich.console import Console
from rich.table import Table

from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    query,
)

from claude_agent.agent import build_options
from claude_agent.config import load_config

from .scorer import question_scorer

console = Console()

# Appended to every GAIA task prompt so the agent outputs a parseable answer
ANSWER_INSTRUCTION = """

IMPORTANT: After completing your research and reasoning, you MUST end your response with your final answer on the very last line in exactly this format:

FINAL ANSWER: <your answer>

Rules for the final answer:
- Be as concise as possible (a number, a few words, or a short comma-separated list)
- Do not use articles (a, an, the) unless they are part of a proper name
- Write numbers as digits, not words
- If the answer is a list, use commas to separate items
- Do not include units unless specifically asked
- Do not include any explanation after "FINAL ANSWER:"
"""


def _load_dataset(level: int | None = None):
    """Load GAIA validation/dev split from HuggingFace.

    Requires:
      1. Accepted access at https://huggingface.co/datasets/gaia-benchmark/GAIA
      2. `huggingface-cli login` (or HF_TOKEN env var)
    """
    from datasets import load_dataset

    ds = load_dataset("gaia-benchmark/GAIA", "2023_all", split="validation")

    if level is not None:
        ds = ds.filter(lambda x: x["Level"] == str(level))

    return ds


def _save_attachment(row, tmpdir: Path) -> Path | None:
    """Download a task's file attachment from HuggingFace and save to tmpdir."""
    fname = row.get("file_name")
    if not fname:
        return None

    repo_path = row.get("file_path")
    if not repo_path:
        return None

    fpath = tmpdir / fname

    try:
        from huggingface_hub import hf_hub_download
        import shutil

        cached = hf_hub_download(
            repo_id="gaia-benchmark/GAIA",
            filename=repo_path,
            repo_type="dataset",
        )
        shutil.copy2(cached, fpath)
        return fpath
    except Exception as e:
        console.print(f"  [yellow]Warning: could not download attachment {fname}: {e}[/yellow]")
        return None


def _build_prompt(question: str, attachment_path: Path | None) -> str:
    """Build the full prompt for a GAIA task."""
    parts = [question]
    if attachment_path:
        parts.append(f"\n\nAn attached file is available at: {attachment_path}")
    parts.append(ANSWER_INSTRUCTION)
    return "\n".join(parts)


def _extract_answer(text: str) -> str | None:
    """Extract the answer after 'FINAL ANSWER:' from agent output."""
    for line in reversed(text.strip().splitlines()):
        line = line.strip()
        if line.upper().startswith("FINAL ANSWER:"):
            return line.split(":", 1)[1].strip()
    return None


async def _run_task(prompt: str, options) -> tuple[str | None, float | None, str]:
    """Run a single GAIA task and return (answer, cost, full_text)."""
    full_text = []
    cost = None

    try:
        async for msg in query(prompt=prompt, options=options):
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        full_text.append(block.text)
            elif isinstance(msg, ResultMessage):
                cost = msg.total_cost_usd
    except Exception as e:
        full_text.append(f"[ERROR: {e}]")

    combined = "\n".join(full_text)
    answer = _extract_answer(combined)
    return answer, cost, combined


def _load_checkpoint(path: Path) -> dict[str, dict]:
    """Load existing results from a JSONL checkpoint."""
    results = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                entry = json.loads(line)
                results[entry["task_id"]] = entry
    return results


def _append_result(path: Path, entry: dict) -> None:
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")


async def run_eval(
    level: int | None = None,
    limit: int | None = None,
    task_id: str | None = None,
    resume_path: Path | None = None,
    max_turns: int | None = None,
    max_budget: float | None = None,
    verbose: bool = False,
) -> None:
    """Run GAIA evaluation."""
    console.print("[bold]Loading GAIA dataset...[/bold]")
    ds = _load_dataset(level=level)
    console.print(f"Loaded {len(ds)} tasks" + (f" (level {level})" if level else ""))

    if task_id:
        ds = ds.filter(lambda x: x["task_id"] == task_id)
        if len(ds) == 0:
            console.print(f"[red]Task {task_id} not found[/red]")
            return

    if limit:
        ds = ds.select(range(min(limit, len(ds))))

    turns_str = str(max_turns) if max_turns else "unlimited"
    budget_str = f"${max_budget}" if max_budget else "unlimited"
    console.print(f"Running {len(ds)} tasks (max_turns={turns_str}, max_budget={budget_str})")

    config = load_config(max_turns=max_turns, max_budget=max_budget)
    options = build_options(config)
    # Disable hooks for eval — they cause noisy SDK errors and aren't needed for benchmarking
    options.hooks = None

    # Checkpoint file
    results_path = resume_path or Path(f"eval_results_{int(time.time())}.jsonl")
    completed = _load_checkpoint(results_path) if resume_path else {}
    console.print(f"Results file: {results_path}")
    if completed:
        console.print(f"Resuming: {len(completed)} tasks already done")

    correct = sum(1 for r in completed.values() if r.get("correct"))
    total = len(completed)

    with tempfile.TemporaryDirectory(prefix="gaia_") as tmpdir:
        tmpdir = Path(tmpdir)

        for i, row in enumerate(ds):
            tid = row["task_id"]
            if tid in completed:
                continue

            question = row["Question"]
            ground_truth = row.get("Final answer", "")
            task_level = row.get("Level", "?")

            console.print(f"\n[bold cyan]Task {i+1}/{len(ds)}[/bold cyan] [dim](L{task_level}, {tid})[/dim]")
            if verbose:
                console.print(f"[dim]{question[:200]}...[/dim]" if len(question) > 200 else f"[dim]{question}[/dim]")

            # Handle file attachment
            attachment = _save_attachment(row, tmpdir)
            prompt = _build_prompt(question, attachment)

            t0 = time.monotonic()
            answer, cost, full_text = await _run_task(prompt, options)
            elapsed = time.monotonic() - t0

            is_correct = question_scorer(answer or "", ground_truth) if ground_truth else None

            if is_correct is True:
                correct += 1
            total += 1

            # Display result
            status = "[green]CORRECT[/green]" if is_correct else "[red]WRONG[/red]" if is_correct is False else "[yellow]?[/yellow]"
            console.print(f"  Answer: {answer or '(none)'}")
            console.print(f"  Expected: {ground_truth or '(hidden)'}")
            console.print(f"  {status}  |  {elapsed:.1f}s  |  ${cost or 0:.4f}")
            console.print(f"  Running: {correct}/{total} ({100*correct/total:.1f}%)")

            entry = {
                "task_id": tid,
                "level": task_level,
                "question": question[:500],
                "model_answer": answer,
                "ground_truth": ground_truth,
                "correct": is_correct,
                "cost_usd": cost,
                "elapsed_s": round(elapsed, 1),
            }
            if verbose:
                entry["full_text"] = full_text[:5000]

            _append_result(results_path, entry)
            completed[tid] = entry

    # Final summary
    console.print("\n")
    _print_summary(completed)


def _print_summary(results: dict[str, dict]) -> None:
    """Print evaluation summary table."""
    by_level: dict[int, list[bool]] = {}
    total_cost = 0.0

    for r in results.values():
        lvl = r.get("level", 0)
        if lvl not in by_level:
            by_level[lvl] = []
        if r.get("correct") is not None:
            by_level[lvl].append(r["correct"])
        total_cost += r.get("cost_usd", 0) or 0

    table = Table(title="GAIA Evaluation Results")
    table.add_column("Level", style="cyan")
    table.add_column("Correct", style="green")
    table.add_column("Total", style="white")
    table.add_column("Accuracy", style="bold")

    all_correct = 0
    all_total = 0

    for lvl in sorted(by_level.keys()):
        scores = by_level[lvl]
        c = sum(scores)
        t = len(scores)
        all_correct += c
        all_total += t
        table.add_row(f"Level {lvl}", str(c), str(t), f"{100*c/t:.1f}%" if t else "N/A")

    table.add_row("Overall", str(all_correct), str(all_total), f"{100*all_correct/all_total:.1f}%" if all_total else "N/A", style="bold")
    console.print(table)
    console.print(f"\nTotal cost: ${total_cost:.2f}")


def main():
    p = argparse.ArgumentParser(description="Run GAIA benchmark evaluation")
    p.add_argument("--level", type=int, choices=[1, 2, 3], help="Filter by difficulty level")
    p.add_argument("--limit", type=int, help="Max number of tasks to run")
    p.add_argument("--task-id", help="Run a single task by ID")
    p.add_argument("--resume", type=Path, help="Resume from a previous results JSONL file")
    p.add_argument("--max-turns", type=int, default=None, help="Max agent turns per task (default: from .env)")
    p.add_argument("--max-budget", type=float, default=None, help="Max USD per task (0=unlimited, default: from .env)")
    p.add_argument("--verbose", "-v", action="store_true", help="Show questions and full output")
    args = p.parse_args()

    asyncio.run(run_eval(
        level=args.level,
        limit=args.limit,
        task_id=args.task_id,
        resume_path=args.resume,
        max_turns=args.max_turns,
        max_budget=args.max_budget,
        verbose=args.verbose,
    ))


if __name__ == "__main__":
    main()
