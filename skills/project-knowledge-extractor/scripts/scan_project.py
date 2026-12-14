#!/usr/bin/env python3
"""Cross-platform project scanner for project-knowledge-extractor.

Uses only Python 3 standard library. Compatible with Windows, macOS, and Linux.
Outputs a structured inventory of key documentation, openspec, build/stack,
API/data/auth clues, config/deployment assets, and version/release clues,
mapped to the 8 standard knowledge blocks.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit
from typing import Dict, List, Set, Tuple

# Ensure UTF-8 output on Windows consoles (avoids GBK/CP936 UnicodeEncodeError)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

EXCLUDED_DIRS: Set[str] = {
    ".git",
    ".svn",
    ".hg",
    ".idea",
    ".vscode",
    ".vs",
    "node_modules",
    ".pnpm-store",
    ".yarn",
    "bower_components",
    "vendor",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".gradle",
    ".m2",
    "dist",
    "build",
    "target",
    "out",
    "obj",
    ".next",
    ".nuxt",
    ".output",
    "coverage",
    "htmlcov",
    ".terraform",
    ".playwright-mcp",
}

EXCLUDED_FILES: Set[str] = {
    ".ds_store",
    "thumbs.db",
    ".gitkeep",
    ".keep",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "cargo.lock",
    "go.sum",
    "composer.lock",
    "gemfile.lock",
}

BINARY_EXTENSIONS: Set[str] = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".svg", ".pdf",
    ".zip", ".tar", ".gz", ".7z", ".rar", ".jar", ".war", ".ear", ".class",
    ".exe", ".dll", ".so", ".dylib", ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp3", ".mp4", ".mov", ".avi", ".wav", ".pyc", ".pyo", ".o", ".a", ".map",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".sqlite", ".db",
}

BUILD_STACK_MAP: Dict[str, str] = {
    "package.json": "Node.js / JS / TS",
    "tsconfig.json": "TypeScript",
    "pom.xml": "Java (Maven)",
    "build.gradle": "Java / Kotlin (Gradle)",
    "build.gradle.kts": "Kotlin / Java (Gradle)",
    "pyproject.toml": "Python",
    "setup.py": "Python",
    "requirements.txt": "Python",
    "go.mod": "Go",
    "cargo.toml": "Rust",
    "composer.json": "PHP",
    "gemfile": "Ruby",
    "cmakelists.txt": "C / C++ (CMake)",
    "makefile": "Make",
}

WORKSPACE_MARKERS: Set[str] = {
    "repo-manifest.yaml",
    "repo-manifest.yml",
    "pnpm-workspace.yaml",
    "nx.json",
    "turbo.json",
    "lerna.json",
}

SOURCE_EXTENSIONS = {".java", ".kt", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte", ".py", ".go", ".rs", ".cs", ".php", ".rb", ".c", ".cpp", ".h", ".swift", ".sh", ".ps1", ".bat", ".cmd"}

DOC_ROOT_DIRS: Set[str] = {"docs", "doc", "documentation", "adr", "architecture", "wiki"}
DEPLOY_DIRS: Set[str] = {"k8s", "kubernetes", "helm", "charts", "deploy", "deployment", "terraform"}
CONFIG_DIRS: Set[str] = {"config", "configs", "conf", "cfg", "cfg-dev"}
CONFIG_EXTENSIONS = {".yml", ".yaml", ".json", ".json5", ".toml", ".ini", ".properties"}

API_NAME_RE = re.compile(
    r"(?:^|[/._-])(openapi|swagger|controllers?|routers?|routes|handlers?|endpoints?|api|rpc|exports|grpc|graphql|webhooks?|cli|cmd)(?:$|[/._-])",
    re.IGNORECASE,
)
DB_NAME_RE = re.compile(
    r"(?:^|[/._-])(schemas?|migrations?|migrate|entit(?:y|ies)|models?|dao|repositor(?:y|ies)|mappers?|ddl|flyway|liquibase)(?:$|[/._-])",
    re.IGNORECASE,
)
AUTH_NAME_RE = re.compile(
    r"(?:^|[/._-])(auth|authn|authz|rbac|acl|permissions?|security|middleware|interceptors?|guards?|polic(?:y|ies)|tenants?|oauth|jwt|licenses?)(?:$|[/._-])",
    re.IGNORECASE,
)
CONFIG_FILE_RE = re.compile(
    r"^(\.env(\..+)?|application([-_.].+)?\.(ya?ml|properties)|bootstrap([-_.].+)?\.(ya?ml|properties)|settings(\..+)?\.py|config\.(ya?ml|json|toml|ini|js|ts))$",
    re.IGNORECASE,
)
DEPLOY_FILE_RE = re.compile(
    r"^(dockerfile(\..+)?|(docker-)?compose(\..+)?\.ya?ml|jenkinsfile|\.gitlab-ci\.yml|vercel\.json|netlify\.toml|procfile|helmfile\.ya?ml|nginx(\..+)?\.conf)$",
    re.IGNORECASE,
)
RELEASE_FILE_RE = re.compile(r"^(changelog|history|releases|release[-_]?notes)(\.(md|mdx|txt|rst))?$", re.IGNORECASE)
README_FILE_RE = re.compile(r"^readme([._-].+)?\.(md|mdx|txt|rst)$", re.IGNORECASE)


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes}B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}KB"
    return f"{size_bytes / (1024 * 1024):.1f}MB"


def get_git_tags(root: Path, limit: int = 20) -> Tuple[List[str], str]:
    """Safely fetch recent git tags without failing when git is absent."""
    if not (root / ".git").exists():
        return [], "not-a-git-repo"
    try:
        proc = subprocess.run(
            ["git", "tag", "--sort=-creatordate"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
        if proc.returncode != 0:
            return [], "git-error"
        tags = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return tags[:limit], "ok"
    except FileNotFoundError:
        return [], "git-not-installed"
    except Exception:
        return [], "git-unavailable"


EXTEND_REF_RE = re.compile(r'["\']\s*extend:([A-Za-z0-9_./-]+(?:@[A-Za-z0-9_.-]+)?)\s*["\']')
CFG_KEY_RE = re.compile(r'["\']?cfgKey["\']?\s*:\s*["\']([^"\']+)["\']')
TOOL_KEY_RE = re.compile(r'["\']?toolKey["\']?\s*:\s*["\']([^"\']+)["\']')
ROUTE_ENDPOINT_RE = re.compile(
    r'(?:@(?:GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|RequestMapping)\s*(?:\([^)]*\))?'
    r'|@(?:app|router)\.(?:get|post|put|delete|patch|route)\s*\([^)]*\)'
    r'|\b(?:router|app)\.(?:get|post|put|delete|patch)\s*\([^)]*\)'
    r'|\bHandleFunc\s*\([^)]*\))',
    re.S,
)
MAX_HINT_FILE_BYTES = 2 * 1024 * 1024


def _read_hint_text(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_HINT_FILE_BYTES:
            return ""
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


# Parse a conservative data-only JSON5 subset. Preserve comment markers inside strings.
CONFIG_TOKEN = re.compile(
    r'''(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')'''
    r'|(?P<comment>//[^\r\n]*|/\*.*?\*/)|(?P<key>[$\w]+)(?=\s*:)'
    r'|(?P<literal>true\b|false\b|null\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|(?P<other>\S)', re.S)
NGINX_LOCATION = re.compile(
    r'''(?:^|[;{}])\s*location\s+(?:(?:\^~|=|~\*?)\s+)?["']?\^?(/[A-Za-z0-9_./-]+)''', re.M)
JS_PROXY = re.compile(r'''["'](/[A-Za-z0-9_./-]+)["']\s*:''')


def read_service_config(text):
    try:
        return json.loads(text)
    except ValueError:
        pass
    tokens = []
    for match in CONFIG_TOKEN.finditer(text):
        kind, value = match.lastgroup, match.group()
        if kind == 'comment':
            continue
        if kind == 'string' and value.startswith("'"):
            # Decode single-quoted data as JSON strings, without executing expressions.
            value = '"' + re.sub(r'''\\.|"''', lambda m: {"\\'": "'", '"': '\\"'}.get(m[0], m[0]), value[1:-1]) + '"'
        elif kind == 'key':
            value = json.dumps(value)
        elif value in (']', '}') and tokens and tokens[-1] == ',':
            tokens.pop()
        tokens.append(value)
    return json.loads(' '.join(tokens))


def service_items(value):
    if isinstance(value, dict):
        name, url = value.get('name'), value.get('url')
        if isinstance(name, str) and re.fullmatch(r'[\w.-]+', name) and isinstance(url, str):
            yield name, url
        value = value.values()
    elif not isinstance(value, list):
        return
    for child in value:
        yield from service_items(child)


def safe_service_url(url):
    # Never export authority, query, fragment or credentials.
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return '<REDACTED>'
    path = parts.path
    if (parts.scheme and not parts.netloc) or not re.fullmatch(r'/?[\w./~-]*', path):
        return '<REDACTED>'
    if re.search(r'(?i)(?:^|/)(?:[\w.-]+\.(?:local|internal|lan|corp)|(?:\d+\.){3}\d+|token|secret|password|api[-_]?key)(?:/|$)', path):
        return '<REDACTED>'
    return ('<HOST>' if parts.netloc else '') + path


def proxy_hints(path, source):
    text = _read_hint_text(path)
    if not text:
        return None
    if path.suffix.lower() == '.conf':
        prefixes = NGINX_LOCATION.findall(re.sub(r'#[^\r\n]*', '', text))
    else:
        text = CONFIG_TOKEN.sub(lambda m: ' ' if m.lastgroup == 'comment' else m[0], text)
        prefixes = JS_PROXY.findall(text)
    prefixes = list(dict.fromkeys(safe_service_url(value) for value in prefixes))
    return {'source': source, 'prefixes': prefixes} if prefixes else None


def build_pre_extraction_hints(root: Path, categories: Dict[str, List[Dict[str, object]]], issues=None) -> Dict:
    """Lightweight general-purpose pre-extraction hints from already-scanned files."""
    if issues is None:
        issues = []
    task_services: List[Dict[str, str]] = []
    extend_refs: List[Dict[str, str]] = []
    seen_extends: Set[Tuple[str, str]] = set()
    for item in categories.get("config_files", []):
        rel = str(item["path"])
        text = _read_hint_text(root / rel)
        if Path(rel).name.lower().startswith("taskservices") and Path(rel).suffix.lower() in {".json", ".json5"}:
            try:
                entries = dict.fromkeys(service_items(read_service_config(text)))
            except (ValueError, RecursionError):
                issues.append({"path": rel, "reason": "unparsed_task_services"})
            else:
                for name, url in entries:
                    task_services.append({"source": rel, "name": name, "url": safe_service_url(url)})
        for target in EXTEND_REF_RE.findall(text):
            pair = (rel, target)
            if pair not in seen_extends:
                seen_extends.add(pair)
                extend_refs.append({"source": rel, "target": target})

    zone_cfg_keys: List[Dict[str, object]] = []
    for item in categories.get("zone_files", []):
        rel = str(item["path"])
        text = _read_hint_text(root / rel)
        keys = list(dict.fromkeys(CFG_KEY_RE.findall(text)))
        if keys:
            zone_cfg_keys.append({"source": rel, "cfg_keys": keys})

    menu_tool_keys: List[Dict[str, object]] = []
    for item in categories.get("menu_files", []):
        rel = str(item["path"])
        text = _read_hint_text(root / rel)
        keys = list(dict.fromkeys(TOOL_KEY_RE.findall(text)))
        if keys:
            menu_tool_keys.append({"source": rel, "tool_keys": keys})

    route_summary: List[Dict[str, object]] = []
    for item in categories.get("api_clues", []):
        rel = str(item["path"])
        if Path(rel).suffix.lower() not in SOURCE_EXTENSIONS:
            continue
        text = _read_hint_text(root / rel)
        if not text:
            continue
        matches = ROUTE_ENDPOINT_RE.findall(text)
        if matches:
            route_summary.append({"source": rel, "endpoint_hint_count": len(matches)})

    proxy_prefixes = []
    seen_proxy_sources = set()
    for item in categories.get("source_files", []) + categories.get("deploy_files", []):
        rel = str(item["path"])
        lname = Path(rel).name.lower()
        if not (lname in {"config.ts", "config.js"} or lname.startswith(("vite.config.", "webpack.config.")) or lname.endswith(".conf")):
            continue
        if rel not in seen_proxy_sources:
            seen_proxy_sources.add(rel)
            hint = proxy_hints(root / rel, rel)
            if hint:
                proxy_prefixes.append(hint)

    return {
        "extend_references": extend_refs,
        "zone_cfg_keys": zone_cfg_keys,
        "menu_tool_keys": menu_tool_keys,
        "route_summary": route_summary,
        "task_services": task_services,
        "proxy_prefixes": proxy_prefixes,
    }


def scan_project(root: Path, max_depth: int = 0, exclude=(), include_dirs=(), output_dir=None, config_files=(), proxy_files=()) -> Dict:
    root = root.resolve()
    if max_depth < 0:
        raise ValueError("max_depth must be nonnegative")
    excluded = []
    issues = []
    generated = {root / "docs/knowledge", root / "docs/project-knowledge"}
    if output_dir:
        generated.add(Path(output_dir).resolve())
    # The Agent resolves init/extend semantics; only explicitly resolved files
    # extend the cfg inventory. Never walk their sibling directories.
    referenced_configs = {}
    for raw in config_files:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = root / candidate
        try:
            relative = candidate.relative_to(root)
            cursor = root
            for part in relative.parts:
                cursor = cursor / part
                if cursor.is_symlink() or (hasattr(cursor, "is_junction") and cursor.is_junction()):
                    raise ValueError("reference_link")
            candidate = candidate.resolve()
            relative = candidate.relative_to(root)
        except (ValueError, OSError, RuntimeError):
            issues.append({"path": "<config-reference>", "reason": "outside_root_or_link"})
            continue
        path = relative.as_posix()
        prefixes = [Path(*relative.parts[:n]).as_posix() for n in range(1, len(relative.parts) + 1)]
        if any(g == candidate or g in candidate.parents for g in generated) or any(p.startswith('.knowledge-') for p in relative.parts):
            reason = "generated_output"
        elif any(fnmatch.fnmatchcase(prefix, pattern) for prefix in prefixes for pattern in exclude):
            reason = "user_excluded"
        elif any(p.lower() in EXCLUDED_DIRS and p.lower() not in include_dirs for p in relative.parts[:-1]):
            reason = "default_excluded"
        elif max_depth and len(relative.parts) - 1 > max_depth:
            reason = "depth_limit"
        elif candidate.suffix.lower() not in CONFIG_EXTENSIONS:
            reason = "unsupported_config_reference"
        else:
            reason = None
        if reason:
            issues.append({"path": path, "reason": reason})
            continue
        try:
            if not candidate.is_file():
                raise OSError()
            size = candidate.stat().st_size
        except OSError:
            issues.append({"path": path, "reason": "missing_config_reference"})
            continue
        referenced_configs[path] = {"path": path, "size": size, "size_human": format_size(size)}
    def walk_error(exc):
        try:
            path = Path(exc.filename).relative_to(root).as_posix()
        except (ValueError, TypeError):
            path = "<unavailable>"
        issues.append({"path": path, "reason": "read_error"})
    stacks: Set[str] = set()
    workspace_files: List[str] = []
    sub_repos: Set[str] = set()

    categories: Dict[str, List[Dict[str, object]]] = {
        "menu_files": [],
        "router_files": [],
        "zone_files": [],
        "init_files": [],
        "service_files": [],
        "readme_files": [],
        "help_docs": [],
        "deployment_docs": [],
        "source_files": [],
        "ui_clues": [],
        "entry_and_ai_docs": [],
        "docs": [],
        "openspec_specs": [],
        "openspec_archive": [],
        "openspec_active_changes": [],
        "build_files": [],
        "api_clues": [],
        "db_clues": [],
        "auth_clues": [],
        "config_files": [],
        "deploy_files": [],
        "release_files": [],
    }

    total_files_seen = 0
    file_candidates = []

    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False, onerror=walk_error):
        current = Path(dirpath)
        try:
            rel_dir = current.relative_to(root)
        except ValueError:
            continue

        parts = rel_dir.parts
        depth = len(parts)

        # Detect nested git repos (multi-repo workspace)
        if depth >= 1 and (".git" in dirnames or ".git" in filenames):
            sub_repos.add(rel_dir.as_posix())

        kept = []
        for d in sorted(dirnames):
            child = current / d
            rel = child.relative_to(root).as_posix()
            reason = None
            if child.is_symlink() or (hasattr(child, "is_junction") and child.is_junction()):
                reason = "directory_link"
            elif child in generated or d.startswith(".knowledge-"):
                reason = "generated_output"
            elif any(fnmatch.fnmatchcase(rel, pattern) for pattern in exclude):
                reason = "user_excluded"
            elif d.lower() in EXCLUDED_DIRS and d.lower() not in include_dirs:
                reason = "default_excluded"
            elif d.lower().startswith("cfg-"):
                reason = "configuration_scope"
            elif max_depth and depth >= max_depth:
                reason = "depth_limit"
                issues.append({"path": rel, "reason": reason})
            if reason:
                excluded.append({"path": rel, "reason": reason})
            else:
                kept.append(d)
        dirnames[:] = kept

        lower_parts = [p.lower() for p in parts]

        for fname in sorted(filenames):
            lname = fname.lower()
            rel_name = (rel_dir / fname).as_posix()
            ext = Path(lname).suffix
            in_cfg = 'cfg' in lower_parts
            config_candidate = (lname in {'init.json', 'sysmenu.json5'}
                                or CONFIG_FILE_RE.match(fname)
                                or (any(p in CONFIG_DIRS for p in lower_parts) and ext in CONFIG_EXTENSIONS))
            if (config_candidate and not in_cfg and lname != 'zone.json'
                    and ext not in SOURCE_EXTENSIONS and not DEPLOY_FILE_RE.match(fname)
                    and lname not in BUILD_STACK_MAP and lname not in WORKSPACE_MARKERS):
                excluded.append({"path": rel_name, "reason": "configuration_scope"})
                continue
            if any(fnmatch.fnmatchcase(rel_name, pattern) for pattern in exclude):
                excluded.append({"path": rel_name, "reason": "user_excluded"})
                continue
            if lname in EXCLUDED_FILES:
                excluded.append({"path": rel_name, "reason": "default_excluded_file"})
                continue
            ext = Path(lname).suffix
            if ext in BINARY_EXTENSIONS or lname.endswith(".min.js") or lname.endswith(".min.css"):
                excluded.append({"path": rel_name, "reason": "binary_or_generated_file"})
                continue

            fpath = current / fname
            if fpath.is_symlink():
                excluded.append({"path": rel_name, "reason": "file_link"})
                continue
            try:
                size = fpath.stat().st_size
            except OSError:
                issues.append({"path": rel_name, "reason": "stat_error"})
                continue

            total_files_seen += 1
            rel_posix = (rel_dir / fname).as_posix() if depth > 0 else fname
            entry = {"path": rel_posix, "size": size, "size_human": format_size(size)}
            file_candidates.append(entry)

            if ext in SOURCE_EXTENSIONS:
                categories["source_files"].append(entry)
                if ext in {".vue", ".svelte", ".jsx", ".tsx"} or any(p in {"pages", "views", "menus", "components"} for p in lower_parts):
                    categories["ui_clues"].append(entry)
            if lower_parts and lower_parts[0] == "specs":
                categories["openspec_specs"].append(entry)

            # Feature-chain assets are kept separately; classification does not parse semantics.
            special = {"sysmenu.json5": "menu_files", "router.ts": "router_files",
                       "zone.json": "zone_files", "init.json": "init_files"}
            if lname in special:
                categories[special[lname]].append(entry)
            if ext in SOURCE_EXTENSIONS and re.search(r"(?:^|[/._-])services?(?:$|[/._-])", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", rel_posix), re.I):
                categories["service_files"].append(entry)
            if README_FILE_RE.match(fname) or lname == "readme":
                categories["readme_files"].append(entry)
            if ext in {".md", ".mdx", ".rst", ".txt", ".html", ".adoc"}:
                if re.search(r"faq|troubleshoot|experience|经验|问题|常见|排障|总结", rel_posix, re.I):
                    categories["help_docs"].append(entry)
                if re.search(r"deploy|install|运维|部署|安装", rel_posix, re.I):
                    categories["deployment_docs"].append(entry)

            # 1. Entry & AI docs
            if lname in {"agents.md", "claude.md"} or README_FILE_RE.match(fname):
                categories["entry_and_ai_docs"].append(entry)
            if lname in WORKSPACE_MARKERS:
                workspace_files.append(rel_posix)
                categories["entry_and_ai_docs"].append(entry)

            # 2. OpenSpec (strictly separated into specs / archive / active changes)
            if "openspec" in lower_parts:
                idx = lower_parts.index("openspec")
                sub = lower_parts[idx + 1 :]
                if sub and sub[0] == "specs":
                    categories["openspec_specs"].append(entry)
                elif len(sub) >= 2 and sub[0] == "changes" and sub[1] == "archive":
                    categories["openspec_archive"].append(entry)
                elif sub and sub[0] == "changes":
                    categories["openspec_active_changes"].append(entry)
                else:
                    categories["docs"].append(entry)
                continue

            # 3. Docs directories
            if ext in {".md", ".mdx", ".rst", ".adoc"} or any(p in DOC_ROOT_DIRS for p in lower_parts):
                categories["docs"].append(entry)

            # 4. Build & stack detection
            if lname in BUILD_STACK_MAP:
                stacks.add(BUILD_STACK_MAP[lname])
                categories["build_files"].append(entry)
            elif ext in {".csproj", ".sln"}:
                stacks.add(".NET / C#")
                categories["build_files"].append(entry)
            elif re.match(r"^requirements.*\.txt$", lname):
                stacks.add("Python")
                categories["build_files"].append(entry)

            # 5. Release / Changelog
            if RELEASE_FILE_RE.match(fname):
                categories["release_files"].append(entry)

            # 6. Deploy & CI/CD
            in_github_workflows = len(lower_parts) >= 2 and lower_parts[0] == ".github" and lower_parts[1] == "workflows"
            in_deploy_dir = any(p in DEPLOY_DIRS for p in lower_parts)
            site_conf = (ext == ".conf" and any(p in {"nginx", "conf.d", "servers", "sites-enabled", "sites-available"}
                                                  or p.startswith("nginx-") for p in lower_parts))
            if DEPLOY_FILE_RE.match(fname) or site_conf or in_github_workflows or in_deploy_dir:
                categories["deploy_files"].append(entry)

            # 7. Config files
            if in_cfg and (ext in CONFIG_EXTENSIONS or CONFIG_FILE_RE.match(fname)):
                categories["config_files"].append(entry)

            # 8. API / DB / Auth clues (skip docs dirs to reduce noise)
            if not any(p in DOC_ROOT_DIRS for p in lower_parts):
                path_text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", rel_posix)
                if ext in {".proto", ".graphql", ".gql"} or API_NAME_RE.search(path_text):
                    categories["api_clues"].append(entry)
                if ext == ".sql" or DB_NAME_RE.search(path_text):
                    categories["db_clues"].append(entry)
                if AUTH_NAME_RE.search(path_text):
                    categories["auth_clues"].append(entry)

    for path, entry in sorted(referenced_configs.items()):
        keys = ['config_files']
        special = {'init.json': 'init_files', 'sysmenu.json5': 'menu_files'}
        if Path(path).name.lower() in special:
            keys.append(special[Path(path).name.lower()])
        for key in keys:
            if not any(item['path'] == path for item in categories[key]):
                categories[key].append(entry)
        if not any(item['path'] == path for item in file_candidates):
            file_candidates.append(entry)
            total_files_seen += 1

    # Determine topology
    if sub_repos:
        topology = "multi-repo-workspace"
    elif workspace_files:
        topology = "monorepo"
    else:
        topology = "single-repo"

    for key in ("source_files", "ui_clues"):
        categories[key].sort(key=lambda entry: entry["path"])
    git_tags, git_status = get_git_tags(root)
    pre_extraction_hints = build_pre_extraction_hints(root, categories, issues)
    # Only explicitly named .conf files can supplement deployment hints outside the root.
    proxies = pre_extraction_hints["proxy_prefixes"]
    for number, raw in enumerate(dict.fromkeys(proxy_files), 1):
        site = root / Path(raw)
        label = f"<proxy-{number}>/{site.name}"
        try:
            if site.suffix.lower() != ".conf" or not site.is_file() or ".." in site.parts:
                raise ValueError()
            if any(p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()) for p in (site, *site.parents)):
                raise ValueError()
            site = site.resolve()
            if any(g in site.parents for g in generated) or any(p.startswith(".knowledge-") for p in site.parts):
                raise ValueError()
            if root not in site.parents and not Path(raw).is_absolute():
                raise ValueError()
            if root in site.parents:
                label = site.relative_to(root).as_posix()
                if not any(item["path"] == label for item in file_candidates):
                    raise ValueError()
                if any(item["source"] == label for item in proxies):
                    continue
            hint = proxy_hints(site, label)
            if hint:
                proxies.append(hint)
            else:
                issues.append({"path": label, "reason": "no_proxy_location"})
        except (ValueError, OSError, RuntimeError):
            issues.append({"path": "<proxy-file>", "reason": "invalid_proxy_file"})

    block_mapping = {
        "1_详细设计文档": ["docs", "menu_files", "router_files", "zone_files", "service_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs", "openspec_specs", "build_files", "api_clues", "db_clues", "auth_clues"],
        "2_产品边界说明": ["entry_and_ai_docs", "docs", "openspec_specs", "openspec_active_changes"],
        "3_开放接口文档": ["service_files", "source_files", "api_clues", "docs", "openspec_specs"],
        "4_功能清单": ["menu_files", "router_files", "zone_files", "service_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs", "openspec_specs", "openspec_active_changes", "api_clues"],
        "5_帮助手册": ["help_docs", "readme_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs"],
        "6_部署手册": ["deployment_docs", "readme_files", "deploy_files", "build_files", "entry_and_ai_docs", "docs"],
        "7_配置说明": ["zone_files", "init_files", "config_files", "source_files", "deploy_files", "docs"],
        "8_版本更新说明": ["readme_files", "release_files", "openspec_archive", "git_tags"],
    }

    return {
        "file_candidates": file_candidates,
        "configuration_scope": {"base": "cfg", "referenced_files": sorted(referenced_configs),
                                "reference_resolution": "agent_required"},
        "scan_status": "PARTIAL" if issues else "PASS",
        "scan_issues": issues,
        "excluded": excluded,
        "project_name": root.name,
        "topology": topology,
        "detected_stacks": sorted(stacks),
        "sub_repositories": sorted(sub_repos),
        "workspace_markers": sorted(workspace_files),
        "total_text_files_scanned": total_files_seen,
        "git_tags_status": git_status,
        "git_tags": git_tags,
        "counts": {k: len(v) for k, v in categories.items()},
        "categories": categories,
        "pre_extraction_hints": pre_extraction_hints,
        "block_mapping": block_mapping,
    }


def render_markdown(data: Dict, max_per_category: int) -> str:
    lines: List[str] = []
    lines.append(f"# 工程扫描清单：{data['project_name']}")
    lines.append("")
    lines.append(f"- **仓库形态**：`{data['topology']}`")
    lines.append(f"- **识别技术栈**：{', '.join(data['detected_stacks']) if data['detected_stacks'] else '未自动识别（请检查根目录源码）'}")
    lines.append(f"- **扫描候选文件总数**：{data['total_text_files_scanned']}")
    if data["sub_repositories"]:
        sub_preview = ", ".join(data["sub_repositories"][:15])
        extra = f" 等共 {len(data['sub_repositories'])} 个" if len(data["sub_repositories"]) > 15 else ""
        lines.append(f"- **检测到子仓库**：{sub_preview}{extra}")
    if data["git_tags"]:
        lines.append(f"- **最近 Git Tags**：{', '.join(data['git_tags'][:10])}")
    else:
        lines.append(f"- **Git Tags**：无（状态：`{data['git_tags_status']}`）")
    lines.append("")

    lines.append(f"- **扫描状态**：{data['scan_status']}；排除 {len(data['excluded'])} 项；异常 {len(data['scan_issues'])} 项。完整清单见 JSON 输出。")
    labels = {
        "menu_files": "功能菜单（cfg 及指定引用内的 sysmenu.json5）",
        "router_files": "功能路由（router.ts）",
        "zone_files": "功能注册与 cfgKey（zone.json）",
        "init_files": "配置注册（init.json）",
        "service_files": "service 调用层候选",
        "readme_files": "README（版本说明优先来源）",
        "help_docs": "经验、问题总结与 FAQ 候选",
        "deployment_docs": "部署说明候选",
        "source_files": "源码完整候选清单（不等于已读取）",
        "ui_clues": "前端页面、菜单与组件线索",
        "entry_and_ai_docs": "A. 工程入口与 AI 规范（AGENTS.md / CLAUDE.md / README / Workspace）",
        "docs": "B1. 工程文档目录（docs / adr / wiki）",
        "openspec_specs": "B2. OpenSpec 现行规范（openspec/specs）",
        "openspec_archive": "B3. OpenSpec 历史归档（openspec/changes/archive）",
        "openspec_active_changes": "B4. OpenSpec 进行中提案（实现状态需核对）",
        "build_files": "C. 构建与依赖清单",
        "api_clues": "D1. 接口契约与路由线索",
        "db_clues": "D2. 数据模型与迁移线索",
        "auth_clues": "D3. 权限与安全线索",
        "config_files": "E1. cfg 配置与已定位的引用文件",
        "deploy_files": "E2. 部署与 CI/CD 资产",
        "release_files": "F. 版本与变更日志",
    }

    lines.append("## 资产计数总览")
    lines.append("")
    lines.append("| 分类 | 命中数 |")
    lines.append("| --- | ---: |")
    for key, label in labels.items():
        lines.append(f"| {label} | {data['counts'][key]} |")
    lines.append("")

    for key, label in labels.items():
        items = data["categories"][key]
        if not items:
            continue
        lines.append(f"## {label}（共 {len(items)}）")
        lines.append("")
        shown = items[:max_per_category]
        for item in shown:
            lines.append(f"- `{item['path']}` ({item['size_human']})")
        if len(items) > max_per_category:
            lines.append(f"- ... 其余 {len(items) - max_per_category} 项已截断（可用 `--max-per-category` 调大或按目录深入查看）")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-platform codebase scanner for 8-block knowledge extraction.")
    parser.add_argument("project_root", nargs="?", default=".", help="Path to the target project root directory.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    parser.add_argument("--max-depth", type=int, default=0, help="Max depth; 0 means unlimited. Truncation is reported.")
    parser.add_argument("--max-per-category", type=int, default=40, help="Max files listed per category in markdown mode.")
    parser.add_argument("--out", help="Optional file path to write the scan output (UTF-8).")
    parser.add_argument("--exclude", action="append", default=[], help="Exclude relative path glob; repeatable.")
    parser.add_argument("--include-dir", action="append", default=[], help="Allow a normally excluded directory name.")
    parser.add_argument("--knowledge-dir", help="Custom knowledge output directory to exclude from sources.")
    parser.add_argument("--config-file", action="append", default=[], help="Exact local file resolved from cfg init/extend references; repeatable, never scans siblings.")
    parser.add_argument("--proxy-file", action="append", default=[], help="Explicit Nginx site .conf, including user-provided absolute files outside root. No sibling traversal.")
    args = parser.parse_args()
    if args.max_depth < 0 or args.max_per_category < 1:
        parser.error("depth must be >= 0 and max-per-category must be >= 1")

    root = Path(args.project_root)
    if not root.exists() or not root.is_dir():
        print(f"ERROR: target directory does not exist: {root}", file=sys.stderr)
        return 1

    result = scan_project(root, max_depth=args.max_depth, exclude=args.exclude, include_dirs={d.lower() for d in args.include_dir}, output_dir=args.knowledge_dir, config_files=args.config_file, proxy_files=args.proxy_file)
    if args.format == "json":
        output = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        output = render_markdown(result, max_per_category=args.max_per_category)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
