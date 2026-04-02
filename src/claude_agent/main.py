"""CLI entry point with one-shot and interactive REPL modes."""

from __future__ import annotations

import argparse
import asyncio
import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.text import Text

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ThinkingBlock,
    ToolUseBlock,
    query,
)

from .agent import build_options
from .config import load_config

console = Console()


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="agent",
        description="General-purpose Claude agent with Exa web tools",
    )
    p.add_argument("prompt", nargs="?", help="One-shot prompt (omit for REPL)")
    p.add_argument("--oneshot", "-1", action="store_true", help="Force one-shot mode")
    p.add_argument("--model", "-m", help="Override model")
    p.add_argument("--max-turns", type=int, help="Override max turns")
    p.add_argument("--max-budget", type=float, help="Override max budget (USD)")
    p.add_argument("--verbose", "-v", action="store_true", help="Show tool use details")
    return p.parse_args()


def _render_message(msg, *, verbose: bool = False) -> None:
    """Render a message to the console."""
    if isinstance(msg, AssistantMessage):
        for block in msg.content:
            if isinstance(block, TextBlock):
                console.print(Markdown(block.text))
            elif isinstance(block, ThinkingBlock) and verbose:
                console.print(
                    Text(f"[thinking] {block.thinking[:200]}...", style="dim italic")
                )
            elif isinstance(block, ToolUseBlock):
                if verbose:
                    console.print(
                        Text(f"  → {block.name}({_short_input(block.input)})", style="dim")
                    )
    elif isinstance(msg, ResultMessage):
        parts = [f"turns={msg.num_turns}"]
        if msg.total_cost_usd is not None:
            parts.append(f"cost=${msg.total_cost_usd:.4f}")
        parts.append(f"time={msg.duration_ms / 1000:.1f}s")
        console.print(Text(f"[{', '.join(parts)}]", style="dim green"))


def _short_input(inp: dict) -> str:
    """Compact representation of tool input."""
    parts = []
    for k, v in inp.items():
        s = str(v)
        if len(s) > 60:
            s = s[:57] + "..."
        parts.append(f"{k}={s!r}")
    return ", ".join(parts[:3])


async def _oneshot(prompt: str, options) -> None:
    """Run a single query and print the response."""
    async for msg in query(prompt=prompt, options=options):
        _render_message(msg, verbose=True)


async def _repl(options, *, verbose: bool = False) -> None:
    """Interactive multi-turn REPL."""
    console.print(
        Text("Claude Agent (Exa) — type 'exit' or Ctrl+D to quit\n", style="bold blue")
    )

    async with ClaudeSDKClient(options=options) as client:
        while True:
            try:
                prompt = console.input("[bold cyan]you>[/bold cyan] ")
            except (EOFError, KeyboardInterrupt):
                console.print("\nGoodbye!")
                break

            if prompt.strip().lower() in ("exit", "quit", "q"):
                console.print("Goodbye!")
                break

            if not prompt.strip():
                continue

            console.print()
            await client.query(prompt)
            async for msg in client.receive_response():
                _render_message(msg, verbose=verbose)
            console.print()


def main() -> None:
    args = _parse_args()

    try:
        config = load_config(
            model=args.model,
            max_turns=args.max_turns,
            max_budget=args.max_budget,
        )
    except KeyError as e:
        console.print(f"[bold red]Configuration error:[/bold red] {e}")
        console.print("Copy .env.example to .env and fill in your API keys.")
        sys.exit(1)

    options = build_options(config)

    if args.prompt or args.oneshot:
        prompt = args.prompt or console.input("Prompt: ")
        asyncio.run(_oneshot(prompt, options))
    else:
        asyncio.run(_repl(options, verbose=args.verbose))


if __name__ == "__main__":
    main()
