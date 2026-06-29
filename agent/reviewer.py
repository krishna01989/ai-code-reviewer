"""
THE AGENT — The brain that orchestrates everything.

Interview concept: This implements the ReAct (Reason + Act) loop.
  1. Claude receives the goal
  2. It reasons about what tool to call next
  3. We execute that tool
  4. Results go back into Claude's context
  5. Repeat until Claude says "I'm done" (stop_reason == "end_turn")
"""

import json
import sys
import os
from pathlib import Path

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.spinner import Spinner
from rich import print as rprint

# Add parent dir so we can import tools
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.code_tools import TOOL_DEFINITIONS, TOOL_FUNCTIONS

console = Console()

SYSTEM_PROMPT = """You are an expert code reviewer. Your job is to review Python code and produce a clear, actionable report.

Follow this review process in order:
1. Use list_files to discover what files exist in the target directory
2. Use check_python_syntax on each file to catch syntax errors first
3. Use read_file to read each file's full content
4. Use search_pattern to look for common issues: 'TODO', 'FIXME', 'password', 'secret', 'print(' (debug prints left in), 'except:' (bare except)
5. After reviewing all files, use write_report to save a Markdown report

Your report must include:
- **Summary**: overall quality score (1-10) and one-line verdict
- **Files Reviewed**: list of files
- **Issues Found**: each issue with severity (🔴 Critical / 🟡 Warning / 🟢 Info), file, line, and description
- **Positive Highlights**: good things you noticed
- **Recommendations**: top 3 actionable improvements

Be specific and educational. Explain WHY each issue matters.
"""


def run_tool(tool_name: str, tool_input: dict) -> str:
    """Execute a tool and return its result as a JSON string."""
    func = TOOL_FUNCTIONS.get(tool_name)
    if not func:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})
    result = func(**tool_input)
    return json.dumps(result, indent=2)


def run_agent(target_path: str, output_report: str = "review_report.md") -> None:
    """
    The core agentic loop.

    This is the heart of the agent — it keeps running until Claude
    decides the task is complete (stop_reason == "end_turn").
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]Error: ANTHROPIC_API_KEY environment variable not set.[/red]")
        console.print("Get your key at: https://console.anthropic.com/")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    # The conversation history — this IS the agent's short-term memory
    messages = [
        {
            "role": "user",
            "content": f"Please review the code in this directory: {target_path}\n\nSave the report to: {output_report}",
        }
    ]

    console.print(Panel(
        f"[bold cyan]AI Code Reviewer[/bold cyan]\n"
        f"Target: [yellow]{target_path}[/yellow]\n"
        f"Report: [yellow]{output_report}[/yellow]",
        border_style="cyan"
    ))

    step = 0

    # ─── THE AGENTIC LOOP ─────────────────────────────────────────────────────
    while True:
        step += 1
        console.print(f"\n[dim]─── Step {step} ──────────────────────────────[/dim]")

        # Ask Claude what to do next
        with console.status("[cyan]Claude is thinking...[/cyan]"):
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",   # fast + cheap for demos
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )

        # Add Claude's response to conversation history
        messages.append({"role": "assistant", "content": response.content})

        # ── Did Claude finish? ─────────────────────────────────────────────
        if response.stop_reason == "end_turn":
            console.print("\n[green]✓ Agent finished![/green]")
            # Print any final text Claude wrote
            for block in response.content:
                if hasattr(block, "text") and block.text:
                    console.print(Markdown(block.text))
            break

        # ── Claude wants to use tools ──────────────────────────────────────
        if response.stop_reason == "tool_use":
            tool_results = []

            for block in response.content:
                if block.type != "tool_use":
                    # Print any reasoning text Claude emits
                    if hasattr(block, "text") and block.text:
                        console.print(f"[italic dim]{block.text}[/italic dim]")
                    continue

                tool_name = block.name
                tool_input = block.input

                console.print(f"[bold green]→ Tool:[/bold green] [yellow]{tool_name}[/yellow]")
                # Print key args without flooding the screen
                for k, v in tool_input.items():
                    display = str(v)[:80] + "…" if len(str(v)) > 80 else str(v)
                    console.print(f"  [dim]{k}:[/dim] {display}")

                # Execute the tool
                result_str = run_tool(tool_name, tool_input)
                result_json = json.loads(result_str)

                # Show a brief result summary
                if "error" in result_json:
                    console.print(f"  [red]✗ Error: {result_json['error']}[/red]")
                elif tool_name == "list_files":
                    console.print(f"  [green]✓ Found {result_json.get('total_found', 0)} files[/green]")
                elif tool_name == "read_file":
                    console.print(f"  [green]✓ Read {result_json.get('lines', '?')} lines[/green]")
                elif tool_name == "check_python_syntax":
                    status = "✓ Syntax OK" if result_json.get("syntax_ok") else f"✗ Syntax error at line {result_json.get('line')}"
                    color = "green" if result_json.get("syntax_ok") else "red"
                    console.print(f"  [{color}]{status}[/{color}]")
                elif tool_name == "search_pattern":
                    console.print(f"  [green]✓ {result_json.get('count', 0)} matches for '{result_json.get('pattern')}'[/green]")
                elif tool_name == "write_report":
                    if result_json.get("success"):
                        console.print(f"  [green]✓ Report saved → {result_json.get('report_path')}[/green]")

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_str,
                })

            # Feed all tool results back to Claude — this closes the loop
            messages.append({"role": "user", "content": tool_results})

        else:
            # Unexpected stop reason
            console.print(f"[yellow]Unexpected stop_reason: {response.stop_reason}[/yellow]")
            break

    console.print(f"\n[bold]Done! Open [cyan]{output_report}[/cyan] to see the full review.[/bold]")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        console.print("Usage: python reviewer.py <path-to-code> [output-report.md]")
        sys.exit(1)
    target = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else "review_report.md"
    run_agent(target, output)
