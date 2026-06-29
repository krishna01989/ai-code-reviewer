# AI Code Reviewer Agent

An autonomous AI agent that reviews Python code, finds bugs and security issues, and produces a detailed Markdown report — powered by Claude (Anthropic) via tool use.

## Demo

```
$ python3 agent/reviewer.py examples/sample_project/

╭─────────────────────────────────────╮
│ AI Code Reviewer                    │
│ Target: examples/sample_project/    │
│ Report: review_report.md            │
╰─────────────────────────────────────╯

─── Step 1 ──────────────────────────
→ Tool: list_files
  directory: examples/sample_project
  ✓ Found 2 files

─── Step 2 ──────────────────────────
→ Tool: check_python_syntax  →  ✓ Syntax OK
→ Tool: check_python_syntax  →  ✓ Syntax OK

─── Step 3 ──────────────────────────
→ Tool: read_file  →  ✓ Read 54 lines (app.py)
→ Tool: read_file  →  ✓ Read 18 lines (utils.py)

─── Step 4 ──────────────────────────
→ Tool: search_pattern  pattern: password  →  3 matches
→ Tool: search_pattern  pattern: except:   →  1 match
→ Tool: search_pattern  pattern: print(    →  4 matches

─── Step 5 ──────────────────────────
→ Tool: write_report  →  ✓ Report saved

✓ Agent finished! Open review_report.md to see the full review.
```

## How It Works — The ReAct Loop

Most LLM apps are one-shot: send a prompt, get a reply. An **agent** is different — it runs in a loop, using tools, until the goal is complete.

```
   Goal
    │
    ▼
┌──────────────────┐
│  Claude (Brain)  │◄──────────────────────┐
│                  │                       │
│  "What should    │                       │
│   I do next?"    │                       │
└────────┬─────────┘                       │
         │ decides to call a tool          │ tool_result
         ▼                                 │ (observation)
┌──────────────────┐                       │
│      Tools       │                       │
│  list_files()    ├───────────────────────┘
│  read_file()     │
│  check_syntax()  │
│  search_pattern()│
│  write_report()  │
└──────────────────┘

Loop ends when Claude returns stop_reason = "end_turn"
```

**Key insight:** Claude never runs code. It *requests* tool calls — your Python code executes them and returns results. Claude is the decision-maker; your app is the executor.

## Architecture

```
ai-code-reviewer/
├── agent/
│   └── reviewer.py        # The agentic loop (ReAct pattern)
├── tools/
│   └── code_tools.py      # Tool implementations + JSON schemas for Claude
├── examples/
│   └── sample_project/    # Intentionally buggy code to review
│       ├── app.py
│       └── utils.py
└── README.md
```

**`tools/code_tools.py`** — Two things in one file:
- Real Python functions (`read_file`, `check_python_syntax`, etc.)
- JSON schemas (`TOOL_DEFINITIONS`) that describe those functions to Claude

**`agent/reviewer.py`** — The loop:
```python
while True:
    response = claude.messages.create(tools=TOOL_DEFINITIONS, messages=messages)
    
    if response.stop_reason == "end_turn":
        break                          # agent is done
    
    if response.stop_reason == "tool_use":
        results = execute_tools(response)          # run the tools
        messages.append(results)                   # feed results back
```

## Setup

**Requirements:** Python 3.8+, an Anthropic API key (free tier available at [console.anthropic.com](https://console.anthropic.com/))

```bash
git clone https://github.com/YOUR_USERNAME/ai-code-reviewer
cd ai-code-reviewer
pip install anthropic rich
export ANTHROPIC_API_KEY="sk-ant-..."
```

## Usage

```bash
# Review the included sample project
python3 agent/reviewer.py examples/sample_project/

# Review your own code
python3 agent/reviewer.py /path/to/your/project/

# Custom report location
python3 agent/reviewer.py /path/to/project/ my_report.md
```

## What the Agent Looks For

| Category | Examples |
|----------|---------|
| Security | Hardcoded passwords/API keys, plain-text credential storage |
| Bugs | Division by zero, missing key checks, off-by-one errors |
| Error handling | Bare `except:` clauses that swallow all exceptions |
| Code quality | Debug `print()` left in, TODO/FIXME comments |
| Style | Missing type hints, undocumented functions |

## Concepts Demonstrated

| Concept | Where in code |
|---------|--------------|
| Agentic loop (ReAct) | `agent/reviewer.py` — the `while True` loop |
| Tool use / Function calling | `tools/code_tools.py` — `TOOL_DEFINITIONS` |
| Tool execution & result passing | `run_tool()` + `tool_results` list |
| Short-term memory (in-context) | `messages` list that grows each step |
| Graceful error handling | Every tool returns `{"error": ...}` on failure |

## Extending This

Ideas for taking this further:

- **GitHub URL input** — accept a repo URL, clone it, review it
- **Multi-language** — add JS/TS tools using `eslint --json`
- **Multi-agent** — separate Security Agent, Performance Agent, Style Agent orchestrated by a master reviewer
- **Streaming** — use `client.messages.stream()` to show Claude's reasoning word-by-word
- **CI integration** — run as a GitHub Action on every PR

## Tech Stack

- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) — Claude API client
- [Rich](https://github.com/Textualize/rich) — terminal formatting
- Python standard library — `ast`, `pathlib`, `json`
