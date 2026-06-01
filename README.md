# ContextForge 🔨

**Transform any codebase into optimized LLM context** — perfect for Claude, GPT, Gemini, and more.

Stop copy-pasting files manually. One command gives you the entire project, formatted perfectly for your AI model's context window.

## Quick Install

```bash
pip install contextforge
```

Or run directly:
```bash
python contextforge.py /path/to/project
```

## Usage

```bash
# Generate markdown context (default)
contextforge /path/to/project

# Target a specific model
contextforge . --model claude-sonnet

# Output formats
contextforge . --format markdown   # Readable, with headers
contextforge . --format json       # Machine-parseable
contextforge . --format xml        # Structured data

# Copy directly to clipboard
contextforge . --clipboard

# Save to file
contextforge ~/projects/myapp -o context.md

# Quick codebase stats
contextforge . --stats

# Limit files (for large projects)
contextforge . --max-files 30
```

## Features

- **Smart file filtering** — respects `.gitignore` patterns, skips binaries
- **File tree visualization** — see the project structure at a glance
- **Token counting** — shows you how much context you're using
- **Model-aware limits** — warns when you exceed your model's context window
- **Multiple formats** — Markdown, JSON, XML
- **Clipboard integration** — one step to paste into any AI chat

## Why Pay?

| Feature | Free (OSS) | Licensed ($25) |
|---------|------------|----------------|
| Basic context generation | ✅ | ✅ |
| Token counting | ✅ | ✅ |
| Clipboard support | ✅ | ✅ |
| **Git diff mode** (only changed files) | ❌ | ✅ |
| **Watch mode** (live updates) | ❌ | ✅ |
| **Priority support** | ❌ | ✅ |
| **Commercial use** | ❌ | ✅ |

## License

- **Open-source projects:** Free
- **Commercial use:** $25 one-time license via [Gumroad](https://gumroad.com/l/contextforge)
