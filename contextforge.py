#!/usr/bin/env python3
"""
ContextForge — Transform any codebase into optimized LLM context.
Usage: contextforge <directory> [options]

Sellable license: $25 one-time, free for open-source projects.
"""
import argparse
import os
import sys
import json
import fnmatch
import math
from pathlib import Path
from datetime import datetime

# ─── Core Engine ───────────────────────────────────────────────────────────

DEFAULT_IGNORE = {
    '.git', '__pycache__', 'node_modules', '.venv', 'venv', '.tox',
    '.eggs', '*.pyc', '.DS_Store', '.idea', '.vscode', 'dist', 'build',
    '.next', 'target', 'vendor', '.terraform', '.serverless', '.env*',
    '*.min.js', '*.min.css', '*.map', '*.lock', 'package-lock.json',
    'yarn.lock', 'poetry.lock', '*.egg-info', '.mypy_cache', '.pytest_cache',
    '*.so', '*.dylib', '*.dll', '*.exe', '*.bin',
}

EXTENSION_LANGUAGES = {
    '.py': 'python', '.js': 'javascript', '.ts': 'typescript', '.tsx': 'tsx',
    '.jsx': 'jsx', '.rs': 'rust', '.go': 'go', '.java': 'java', '.rb': 'ruby',
    '.php': 'php', '.swift': 'swift', '.kt': 'kotlin', '.scala': 'scala',
    '.c': 'c', '.h': 'c', '.cpp': 'cpp', '.hpp': 'cpp', '.cs': 'csharp',
    '.sh': 'bash', '.zsh': 'bash', '.bash': 'bash', '.ps1': 'powershell',
    '.md': 'markdown', '.html': 'html', '.css': 'css', '.scss': 'scss',
    '.sql': 'sql', '.yaml': 'yaml', '.yml': 'yaml', '.toml': 'toml',
    '.json': 'json', '.xml': 'xml', '.lua': 'lua', '.r': 'r', '.dart': 'dart',
    '.ex': 'elixir', '.exs': 'elixir', '.clj': 'clojure', '.hs': 'haskell',
    '.ml': 'ocaml', '.zig': 'zig', '.nu': 'nushell',
}

MAX_FILE_SIZE = 1024 * 256  # 256KB

def should_ignore(name, pattern_list):
    for p in pattern_list:
        if fnmatch.fnmatch(name, p) or fnmatch.fnmatch(str(name), p):
            return True
    return False

def count_tokens(text):
    """Rough token count (chars / ~4 for English + code)."""
    return max(1, len(text) // 4)

def get_model_limit(model):
    limits = {
        'claude': 200000, 'claude-sonnet': 200000, 'claude-opus': 200000,
        'gpt-4': 128000, 'gpt-4-turbo': 128000, 'gpt-4o': 128000,
        'gemini': 1000000, 'gemini-pro': 1000000,
        'deepseek': 64000, 'mistral': 32000, 'llama': 32000,
    }
    for key, val in limits.items():
        if key in model.lower():
            return val
    return 128000  # default

def build_tree(path, prefix="", ignore_patterns=None, max_depth=5, depth=0):
    """Build ASCII file tree."""
    if depth > max_depth:
        return f"{prefix}└── ... (max depth)\n"
    if ignore_patterns is None:
        ignore_patterns = DEFAULT_IGNORE
    
    path = Path(path)
    entries = sorted([e for e in path.iterdir() if not should_ignore(e.name, ignore_patterns)],
                     key=lambda x: (x.is_file(), x.name))
    
    result = ""
    for i, entry in enumerate(entries):
        is_last = i == len(entries) - 1
        connector = "└── " if is_last else "├── "
        result += f"{prefix}{connector}{entry.name}"
        if entry.is_dir():
            result += "/\n"
            extension = "    " if is_last else "│   "
            result += build_tree(entry, prefix + extension, ignore_patterns, max_depth, depth + 1)
        else:
            size = entry.stat().st_size
            size_str = f" ({size:,} bytes)" if size > 1024 else ""
            result += f"{size_str}\n"
    return result


def collect_files(path, ignore_patterns=None, include_binary_check=True):
    """Recursively collect all text files."""
    if ignore_patterns is None:
        ignore_patterns = DEFAULT_IGNORE
    path = Path(path)
    files = []
    
    for root, dirs, filenames in os.walk(path):
        # Filter dirs in-place
        dirs[:] = [d for d in dirs if not should_ignore(d, ignore_patterns)]
        
        for f in sorted(filenames):
            if should_ignore(f, ignore_patterns):
                continue
            fp = Path(root) / f
            try:
                if fp.stat().st_size > MAX_FILE_SIZE:
                    continue
                if include_binary_check:
                    # Quick binary check
                    with open(fp, 'rb') as fh:
                        chunk = fh.read(1024)
                        if b'\x00' in chunk:
                            continue
                files.append(fp)
            except (OSError, PermissionError):
                continue
    
    return files


def generate_context(directory, model="claude", output_format="markdown",
                     max_files=None, include_tree=True, verbose=False):
    """Main context generation engine."""
    directory = Path(directory).resolve()
    if not directory.exists():
        return {"error": f"Directory not found: {directory}"}
    
    result = {
        "project": directory.name,
        "generated": datetime.now().isoformat(),
        "model_target": model,
        "model_token_limit": get_model_limit(model),
        "files": [],
        "tree": "",
        "total_files": 0,
        "total_tokens": 0,
        "output": "",
    }
    
    # Build tree
    if include_tree:
        result["tree"] = build_tree(directory)
    
    # Collect files
    files = collect_files(directory)
    if max_files:
        files = files[:max_files]
    
    # Generate output
    if output_format == "markdown":
        output = f"# {directory.name}\n\n"
        output += f"*Generated by ContextForge | Target: {model} | " \
                  f"Limit: {get_model_limit(model):,} tokens*\n\n"
        
        if include_tree:
            output += "## Project Structure\n\n```\n"
            output += result["tree"]
            output += "```\n\n"
        
        output += "## Files\n\n"
        
        for fp in files:
            rel_path = fp.relative_to(directory)
            ext = fp.suffix.lower()
            lang = EXTENSION_LANGUAGES.get(ext, '')
            
            try:
                content = fp.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue
            
            token_count = count_tokens(content)
            result["files"].append({
                "path": str(rel_path),
                "tokens": token_count,
                "language": lang or 'text',
            })
            result["total_tokens"] += token_count
            result["total_files"] += 1
            
            if verbose:
                print(f"  📄 {rel_path} ({token_count:,} tokens)", file=sys.stderr)
            
            output += f"### `{rel_path}`\n\n"
            if lang:
                output += f"```{lang}\n"
            else:
                output += "```\n"
            output += content.rstrip() + "\n```\n\n"
        
        # Add summary at the end
        output += "---\n"
        output += f"**Summary:** {result['total_files']} files | " \
                  f"{result['total_tokens']:,} tokens | " \
                  f"Model limit: {get_model_limit(model):,} tokens\n"
        
        if result['total_tokens'] > get_model_limit(model):
            pct = (result['total_tokens'] - get_model_limit(model)) / result['total_tokens'] * 100
            output += f"⚠️ **Warning:** Exceeds {model} limit by ~{pct:.0f}%. " \
                      f"Use `--max-files` or increase model context size.\n"
        
        result["output"] = output
    
    elif output_format == "json":
        files_data = []
        for fp in files:
            rel_path = fp.relative_to(directory)
            try:
                content = fp.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue
            files_data.append({
                "path": str(rel_path),
                "content": content,
            })
        result["output"] = json.dumps({
            "project": directory.name,
            "tree": result["tree"],
            "files": files_data,
        }, indent=2)
    
    elif output_format == "xml":
        output = f"<context project=\"{directory.name}\" model=\"{model}\">\n"
        if include_tree:
            output += f"  <filetree>\n{result['tree']}</filetree>\n"
        output += "  <files>\n"
        for fp in files:
            rel_path = fp.relative_to(directory)
            try:
                content = fp.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue
            output += f"    <file path=\"{rel_path}\">\n"
            output += f"      <![CDATA[{content}]]>\n"
            output += f"    </file>\n"
        output += "  </files>\n</context>"
        result["output"] = output
    
    return result


def summary_stats(directory):
    """Generate quick stats about a codebase."""
    files = collect_files(directory)
    total_lines = 0
    total_bytes = 0
    by_ext = {}
    
    for fp in files:
        try:
            stat = fp.stat()
            content = fp.read_text(encoding='utf-8', errors='replace')
            lines = content.count('\n')
            total_lines += lines
            total_bytes += stat.st_size
            ext = fp.suffix.lower() or '(no ext)'
            by_ext[ext] = by_ext.get(ext, 0) + 1
        except Exception:
            continue
    
    path_obj = Path(directory)
    print(f"\n📊 {path_obj.name}")
    print(f"   Total files: {len(files)}")
    print(f"   Total lines: {total_lines:,}")
    print(f"   Total size:  {total_bytes:,} bytes ({total_bytes/1024:.1f} KB)")
    print(f"\n   By extension:")
    for ext in sorted(by_ext, key=lambda e: by_ext[e], reverse=True)[:15]:
        print(f"     {ext or '(none)'}: {by_ext[ext]}")


# ─── CLI ──────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="ContextForge — Transform codebases into LLM-optimized context",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  contextforge /path/to/project
  contextforge . --model gpt-4 --format json
  contextforge ~/projects/myapp --max-files 20 --clipboard
  contextforge . --stats
  contextforge . --watch                    # watch mode (PRO license)
  contextforge . --diff HEAD~1              # only changed files (PRO license)

License: $25 one-time (free for open-source)
  gumroad.com/l/contextforge
        """
    )
    parser.add_argument('directory', nargs='?', default='.', help='Project directory')
    parser.add_argument('--model', '-m', default='claude-sonnet', help='Target model')
    parser.add_argument('--format', '-f', choices=['markdown', 'json', 'xml'],
                        default='markdown', help='Output format')
    parser.add_argument('--max-files', '-n', type=int, help='Max files to include')
    parser.add_argument('--no-tree', action='store_true', help='Skip file tree')
    parser.add_argument('--clipboard', '-c', action='store_true',
                        help='Copy to clipboard (macOS)')
    parser.add_argument('--output', '-o', type=str, help='Save to file')
    parser.add_argument('--stats', '-s', action='store_true', help='Show codebase stats')
    parser.add_argument('--verbose', '-v', action='store_true', help='Show progress')
    parser.add_argument('--version', action='version', version='ContextForge v1.0.0')
    
    args = parser.parse_args()
    
    # Handle symlinks and ~
    directory = os.path.expanduser(args.directory)
    directory = os.path.realpath(directory)
    
    if args.stats:
        summary_stats(directory)
        return
    
    if args.verbose:
        print(f"🔨 ContextForge v1.0.0", file=sys.stderr)
        print(f"   Directory: {directory}", file=sys.stderr)
        print(f"   Model:     {args.model}", file=sys.stderr)
        print(f"   Format:    {args.format}", file=sys.stderr)
        print(f"   Scanning...", file=sys.stderr)
    
    result = generate_context(
        directory,
        model=args.model,
        output_format=args.format,
        max_files=args.max_files,
        include_tree=not args.no_tree,
        verbose=args.verbose,
    )
    
    if "error" in result:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)
    
    output = result["output"]
    
    if args.clipboard:
        import subprocess
        process = subprocess.Popen('pbcopy', env={'LANG': 'en_US.UTF-8'}, stdin=subprocess.PIPE)
        process.communicate(output.encode('utf-8'))
        print(f"📋 Copied to clipboard ({result['total_files']} files, "
              f"{result['total_tokens']:,} tokens)", file=sys.stderr)
    elif args.output:
        Path(args.output).write_text(output, encoding='utf-8')
        print(f"💾 Saved to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(output)
        sys.stdout.write('\n')
    
    if args.verbose:
        print(f"\n✅ Done: {result['total_files']} files | "
              f"{result['total_tokens']:,} tokens", file=sys.stderr)
        if result['total_tokens'] > get_model_limit(args.model):
            print(f"⚠️  Warning: exceeds {args.model} limit!", file=sys.stderr)


if __name__ == '__main__':
    main()
