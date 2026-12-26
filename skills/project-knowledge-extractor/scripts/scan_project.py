#!/usr/bin/env python3
"""Cross-platform project scanner for project-knowledge-extractor.

Uses only Python 3 standard library. Compatible with Windows, macOS, and Linux.
Outputs a structured inventory of key documentation, openspec, build/stack,
API/data/auth clues, config/deployment assets, and version/release clues,
mapped to the 10 standard knowledge blocks.
"""

from __future__ import annotations

import argparse
import hashlib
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
    ".hope",
    ".trae",
    ".codex",
    ".cursor",
    ".claude",
    ".windsurf",
    ".agents",
    ".gemini",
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


MIDDLEWARE = {
    "东方通": r"东方通|tong[ ._-]?web|dongfangtong",
    "宝兰德": r"宝兰德|bessystem|(?<![a-z])bes(?:appserver|webserver)?(?![a-z])",
    "普元": r"普元|primeton",
}
PRODUCT_RELEASE = re.compile(
    r"^[ :：=_/-]*(?:版本[ :：]*)?(v?\d{1,4}(?:[._-][a-z0-9]{1,10}){0,6})(?![a-z0-9_.])", re.I)


def middleware_history(repo):
    """Search reachable local refs. Keep locators, never export raw commit bodies."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=True, timeout=30).stdout

    try:
        shallow = git("rev-parse", "--is-shallow-repository").strip() == "true"
        log = git("log", "--all", "--no-notes", "--no-show-signature", "-i", "-E",
                  "--grep=东方通|tong[ ._-]?web|dongfangtong|宝兰德|bes|普元|primeton|国产.*中间件",
                  "--format=%H%x00%as%x00%B", "-z")
    except (OSError, subprocess.SubprocessError):
        return {"status": "unavailable", "matches": []}
    fields = iter(log.split("\0"))
    matches = []
    for commit, date, message in zip(fields, fields, fields):
        products = {}
        for name, pattern in MIDDLEWARE.items():
            for hit in re.finditer(pattern, message, re.I):
                versions = products.setdefault(name, [])
                token = PRODUCT_RELEASE.match(message[hit.end():])
                if token and not re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", token[1]):
                    if token[1] not in versions:
                        versions.append(token[1])
        if products or re.search(r"国产.*中间件", message):
            matches.append({"commit": commit, "date": date, "version_hints": products})
    return {"status": "shallow" if shallow else "ok", "matches": matches}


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


SUPPORT_ALIASES = {
    "PG": r"postgres(?:ql)?|pg", "人大金仓": r"人大金仓|金仓|kingbase(?:es)?",
    "海量": r"海量(?:数据)?|vastbase(?:\s+g100)?", "达梦": r"达梦|dm",
    "HopeDB": r"hopedb",
    "东方通": r"东方通|tongweb", "宝兰德": r"宝兰德|bes", "普元": r"普元|primeton",
}
SUPPORT_PATTERN = re.compile(
    r"(?<![a-z0-9_])(?:" + "|".join(f"(?P<{k}>{v})" for k, v in SUPPORT_ALIASES.items())
    + r")(?![a-z_])(?:[ \t:：|\x60-]*(?:版本\s*)?(?P<version>v?\d{1,4}(?:\.\d{1,4}){0,4}(?:[cgri]|\.x)?)(?![a-z0-9_.]))?",
    re.I,
)


def support_candidates(root, categories):
    """Locate product mentions without copying raw lines or inferring support."""
    seen = set()
    for group in ("docs", "readme_files", "deployment_docs", "release_files",
                  "deploy_files", "build_files", "db_clues", "config_files"):
        for item in categories.get(group, []):
            rel = item["path"]
            if rel in seen:
                continue
            seen.add(rel)
            for number, line in enumerate(_read_hint_text(root / rel).splitlines(), 1):
                for match in SUPPORT_PATTERN.finditer(line):
                    version = match["version"] or ""
                    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", version):
                        version = ""  # May be a host address. Verify in the original file.
                    yield {"source": rel, "line": number, "product": next(k for k in SUPPORT_ALIASES if match[k]),
                           "version_hint": version}


BEHAVIOR_PATTERNS = {
    "random": re.compile(r"\b(?:Math\.random|random\.(?:choice|randint)|nextInt)\s*\("),
    "timer": re.compile(r"\b(?:setInterval|clearInterval|setTimeout|clearTimeout)\s*\("),
    "mock": re.compile(r"\b(?:mock\w*|fakeData|demoData)\b", re.I),
    "fixed_parameter": re.compile(r"""\b(?:type|year|orgId|regionCode)['"]?\s*[:=]\s*(?:['"][^'"\r\n]{1,64}['"]|\d+\b)""", re.I),
}


RENDER_SIGNALS = {
    "chart": r"\b(?:echarts|ReactEcharts|setOption|yAxisIndex|dataZoom|series|getOption)\b",
    "metric": r"\b(?:percent|toFixed|outStatistics|statisticType|groupByFieldsForStatistics)\b",
    "map": r"\b(?:mapWnd|MapView|Popup|visibleLayers|layerDefs|addLayer|mapcfg)\b",
    "form": r"\b(?:validateFields|FormItem|Form\.Item|onFinish)\b",
    "table": r"\b(?:Table|dataSource|pagination|rowKey)\b",
    "state": r"\b(?:setState|useState|useEffect|componentDidMount|onChange)\b",
}
METHOD = r"(?:get|post|put|delete|patch|head|options|request)"
CALL = rf"(?:Http\.{METHOD}|fetch|(?:axios|request)(?:\.{METHOD})?|QueryHelper(?:\.\w+)?)"
RENDER_SIGNALS["api_contract"] = rf"\b(?:{CALL}\s*\(|(?:url|path)\s*:)"
BEHAVIOR_PATTERNS.update({key: re.compile(pattern, re.I) for key, pattern in RENDER_SIGNALS.items()})
LITERAL = r"""['"`]([^'"`\s]+)['"`]"""
REQUEST_PATH = re.compile(
    rf"\b(?:{CALL}\s*\(\s*|(?:path|url)\s*:\s*)(?:[^?;,'\"`\n]{{1,120}}\?\s*{LITERAL}\s*:\s*)?{LITERAL}", re.I)
ACTIONS = {
    "tab": r"\b(?:Tabs|TabPane|activeKey)\b",
    "action": r"\b(?:Button|onClick)\b",
    "dialog": r"\b(?:Modal|Dialog|Popup|showPopup\w*)\b",
    "filter": r"\b(?:Select|DatePicker|RangePicker)\b",
    "chart": r"\b(?:series|setOption|dataZoom)\b",
    "form": r"\b(?:Form|validateFields|onFinish)\b",
    "map": r"\b(?:identify|draw|highlight|mapWnd|addLayer)\b",
    "export": r"\b(?:download\w*|export\w+|saveAs)\b",
    "permission": r"\b(?:hasPermission|permission|canEdit|OperateRuleType|hasAuth)\b",
}
ACTION_RE = re.compile("|".join(f"(?P<{key}>{pattern})" for key, pattern in ACTIONS.items()), re.I)


NON_API_ASSET_EXT = (
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp",
    ".css", ".less", ".scss", ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp3", ".mp4", ".wav",
)
HEX_ID_RE = re.compile(r"^[0-9a-f]{16,}$", re.I)
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def request_locations(text):
    """Separate explicit request arguments from unrelated path/url metadata."""
    code = JS_SKIP.sub(lambda m: " " * len(m[0]), text)
    tokens = iter(re.finditer(rf"\b{CALL}\s*\(\s*\{{|[{{}}]", code, re.I))
    token = next(tokens, None)
    stack = []
    for hit in REQUEST_PATH.finditer(text):
        while token and token.start() < hit.start():
            if token[0] == "}":
                if stack:
                    stack.pop()
            else:
                stack.append(token[0] != "{")
            token = next(tokens, None)
        if code[hit.start()].isspace():
            continue
        direct = not re.match(r"(?:path|url)\s*:", hit[0], re.I)
        yield hit, direct or bool(stack and stack[-1])


def request_candidates(text):
    offset, number = 0, 1
    for hit, explicit in request_locations(text):
        number += text.count("\n", offset, hit.start())
        offset = hit.start()
        for raw in dict.fromkeys(filter(None, hit.groups())):
            if "://" in raw or raw.startswith("//") or re.search(r"token|password|secret|api[-_]?key", raw, re.I):
                continue
            path, _, query = raw.split("#", 1)[0].partition("?")
            if not path or not re.fullmatch(r"[\w./{}$:-]+", path):
                continue
            lower = path.lower()
            if not explicit and (path.startswith(("$.", "./", "../"))
                    or lower.endswith(NON_API_ASSET_EXT)
                    or HEX_ID_RE.fullmatch(path)
                    or UUID_RE.fullmatch(path)
                    or ("/" not in path and path.count(".") >= 2)):
                continue
            item = {"path": path, "line": number}
            if query:
                item["query_keys"] = sorted({p.split("=", 1)[0] for p in query.split("&")
                                             if re.match(r"^[a-zA-Z_][\w.-]*=", p)})
            yield item


def subfeatures(text):
    for n, line in enumerate(text.splitlines(), 1):
        for kind in sorted({hit.lastgroup for hit in ACTION_RE.finditer(line)}):
            yield {"kind": kind, "line": n}


OPTION_SIGNAL = re.compile(
    r"\b(?:Radio(?:\.Group)?|Checkbox(?:\.Group)?|Select(?:\.Option)?|Segmented|Tabs|TabPane|"
    r"Switch|enum|options|choices|defaultValue|activeKey|checkedList)\b|"
    r"\bcase\s+[^:\n]{1,80}:|\bv-for\b|\bv-model\b|\b(?:label|value)\s*:")


def option_candidates(text):
    """Only emit identifiers and locations. Never copy raw values or request data."""
    for number, line in enumerate(text.splitlines(), 1):
        if OPTION_SIGNAL.search(line):
            yield {"kind": "option_source", "line": number}
    tag = re.compile(r"<([A-Z][\w.]*)\b([^<>]{1,3000})>")
    binding = re.compile(r"\b([\w$]+)\s*=\s*\{\s*([\w$.]+)\s*\}")
    offset, number = 0, 1
    for match in tag.finditer(text):
        number += text.count("\n", offset, match.start())
        offset = match.start()
        props = dict(binding.findall(match[2]))
        if any(re.match(r"^(?:on\w+|set[A-Z]\w*|active\w*|value|checked|options|items|selected\w*)$", key)
               for key in props):
            yield {"kind": "control", "line": number,
                   "component": match[1], "bindings": props}


def behavior_candidates(root, sources):
    for entry in sources:
        rel = entry["path"]
        if entry["size"] > MAX_HINT_FILE_BYTES:
            yield {"path": rel, "skipped": "size_limit"}
            continue
        text = _read_hint_text(root / rel)
        if not text and entry["size"]:
            yield {"path": rel, "skipped": "unreadable"}
            continue
        hits = {}
        for kind, pattern in BEHAVIOR_PATTERNS.items():
            match = pattern.search(text)
            if match:
                hits[kind] = text.count("\n", 0, match.start()) + 1
        actions = list(subfeatures(text))
        options = list(option_candidates(text))
        if hits or actions or options:
            row = {"path": rel, "first_lines": hits}
            if options:
                row["option_candidates"] = options
            if actions:
                row["subfeature_candidates"] = actions
            if "api_contract" in hits:
                row["request_candidates"] = list(request_candidates(text))
            yield row


# Hints only. Resolve aliases and confirm actual consumers before documenting reuse.
SHARED_PATH = re.compile(
    r"(?:^|[/_-])(?:components?|shared|common|widgets?|hooks?|composables?|"
    r"helpers?|utils?|middleware|interceptors?|filters?|adapters?|providers?|"
    r"facades?|starters?|framework|infrastructure)(?:/|$)", re.I)
WEB_EXTS = (".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".mjs", ".cjs")
WEB_IMPORT = re.compile(r"""(?:\bfrom\s*|\b(?:require|import)\s*\(\s*|^\s*import\s*)['"]([@.][^'"\s]+)['"]""", re.M)
JAVA_IMPORT = re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+)\s*;", re.M)


# Static hints, not a JS evaluator. Keep only identifiers and source locations.
JS_NAME = r"[A-Za-z_$][\w$]*"
HOST = r"(?:window|globalThis|\$|ecity|mapWnd|mapObj)"
JS_SKIP = re.compile(r"""//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`""")
HOST_ASSIGN = re.compile(rf"(?<![\w$])({HOST}(?:\.{JS_NAME})+)\s*=\s*(?!=|>)")
HOST_OBJECT = re.compile(rf"\b(?:const|let|var)\s+(mapObj|mapWnd)\s*(?::[^=;\n]+)?=\s*\{{")
OBJECT_KEY = re.compile(rf"\s*({JS_NAME})\s*:\s*")
HOST_USE = re.compile(rf"(?<![\w$])({JS_NAME}(?:\.{JS_NAME})+)")
DEFAULT_IMPORT = re.compile(rf"""\bimport\s+({JS_NAME})\s+from\s*['"]([^'"]+)['"]""")


def object_members(code, start):
    depth = 0
    for token in re.finditer(r"[{}(),\[\]]", code[start:]):
        i = start + token.start()
        char = token[0]
        if char in "{([":
            depth += 1
        elif char in "})]":
            depth -= 1
            if not depth:
                break
        if depth == 1 and char in "{,":
            key = OBJECT_KEY.match(code, i + 1)
            if key:
                yield key[1], key.end()


def runtime_hints(text, rel, resolved, registry, mounted, uses):
    code = JS_SKIP.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)
    bindings = {m[1]: resolved[m[2]] for m in DEFAULT_IMPORT.finditer(text)
                if m[2] in resolved and code.startswith("import", m.start())}

    for m in re.finditer(r"""\bimport\s*\{([^}]+)\}\s*from\s*['"]([^'"]+)['"]""", text):
        if m[2] in resolved and code.startswith("import", m.start()):
            for spec in m[1].split(","):
                local = re.split(r"\s+as\s+", spec.strip())[-1]
                if re.fullmatch(JS_NAME, local):
                    bindings[local] = resolved[m[2]]

    def register(name, start):
        rhs = code[start:start + 180]
        factory = re.match(r"(?:\([^()]*\)|[\w$]+)\s*=>\s*", rhs)
        if factory:
            rhs = rhs[factory.end():]
        origin = re.match(rf"(?:await\s+)?(?:new\s+)?({JS_NAME}(?:\.{JS_NAME})*)", rhs)
        if not origin and not factory and not rhs.startswith("{"):
            return
        symbol = origin[1] if origin else ""
        source = bindings.get(symbol.split('.')[0])
        kind = "factory" if factory else "instance" if rhs.startswith("new ") else "binding"
        item = {"path": rel, "line": code.count("\n", 0, start) + 1, "kind": kind}
        if source:
            item["implementation"] = source
            mounted.setdefault(source, set()).add(name)
        registry.setdefault(name, []).append(item)

    for match in HOST_ASSIGN.finditer(code):
        if code.startswith("{", match.end()):
            for key, pos in object_members(code, match.end()):
                register(match[1].split(".")[-1] + "." + key, pos)
        elif re.match(r"(?:new\s+|\([^()]*\)\s*=>|[\w$]+\s*=>)", code[match.end():match.end()+120]):
            register(".".join(match[1].split(".")[-2:]), match.end())
    for match in HOST_OBJECT.finditer(code):
        for key, pos in object_members(code, match.end()-1):
            register(match[1] + "." + key, pos)

    code = re.sub(r"\(window\s+as\s+any\)", "window", code).replace("?.", ".")
    code = re.sub(r"\bgetMapWindow\(\)", "mapWnd", code)
    aliases = dict(re.findall(rf"\b(?:const|let|var)\s+({JS_NAME})\s*(?::[^;=\n]+)?=\s*((?:window|globalThis|mapWnd|mapObj)(?:\.{JS_NAME})*)\b", code))
    # Include common destructuring of an accessor result or host instance.
    for match in re.finditer(r"\b(?:const|var|let)\s*\{([^{}]+)\}\s*=\s*(mapWnd|mapObj)\b", code):
        for field in match[1].split(","):
            key = field.split(":")[0].strip()
            if re.fullmatch(JS_NAME, key):
                uses.setdefault(match[2] + "." + key, set()).add(rel)
    for match in HOST_USE.finditer(code):
        parts = match[1].split(".")
        if parts[0] in aliases:
            parts = aliases[parts[0]].split(".") + parts[1:]
        # Follow custom globals such as window.viewer.inspector.show().
        if (parts[0] in ("window", "globalThis") and len(parts) >= 3
                and parts[1] not in ("open", "document", "screen", "location", "navigator", "$")):
            uses.setdefault(parts[1] + "." + parts[2], set()).add(rel)
        for i, base in enumerate(parts[:-1]):
            if base in ("mapWnd", "mapObj", "window", "globalThis", "ecity"):
                if parts[i+1] not in ("$", "ecity", "top", "mapWnd", "mapObj"):
                    uses.setdefault(base + "." + parts[i+1], set()).add(rel)


MODULE_PATH = re.compile(r"(?:^|/)(components?|utils?|shared|helpers?|hooks?|composables?)(?=/)", re.I)
MODULE_IMPORT = re.compile(r"""\bimport\s+([\w$*,\s{}]+?)\s+from\s*['"]([^'"\n]+)['"]""")
EXPORT_DECL = re.compile(rf"\bexport\s+(default\s+)?(?:async\s+)?(class|function|const|let|var)\s+({JS_NAME})")
PUBLIC_MEMBER = re.compile(rf"^\s*public\s+(?:static\s+)?(?:async\s+)?({JS_NAME})\s*(?:\(|<|=\s*(?:async\s*)?\()", re.M)
JSX_OPEN = re.compile(r"<([A-Z][\w$]*(?:\.[\w$]+)*)(?=[\s/>])")


def named_bindings(spec):
    for item in spec.split(','):
        parts = re.split(r"\s+as\s+", item.strip())
        if all(re.fullmatch(JS_NAME, value) for value in parts):
            yield parts[0], parts[-1]


def module_symbols(rel, text, resolved, usages):
    """Record definitions and use sites separately. Never include argument values."""
    code = JS_SKIP.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)
    bindings = {}
    for m in MODULE_IMPORT.finditer(text):
        if not code.startswith("import", m.start()) or m[2] not in resolved:
            continue
        path = resolved[m[2]]
        spec = m[1].strip()
        default = re.match(rf"({JS_NAME})(?:\s*,|$)", spec)
        if default:
            bindings[default[1]] = (path, "default")
        if "{" in spec:
            for exported, local in named_bindings(spec.split("{", 1)[1].split("}")[0]):
                bindings[local] = (path, exported)
        ns = re.search(rf"\*\s+as\s+({JS_NAME})", spec)
        if ns:
            bindings[ns[1]] = (path, "*")

    def use(local, kind, pos, attrs=()):
        first, _, member = local.partition(".")
        if first not in bindings:
            return
        target, exported = bindings[first]
        if exported == "*":
            exported = member.split(".")[0]
        usages.setdefault(target, []).append({
            "file": rel, "line": code.count("\n", 0, pos) + 1, "kind": kind,
            "local": local, "export": exported, "props": list(attrs)
        })

    for m in JSX_OPEN.finditer(code):
        if m[1].split('.')[0] not in bindings:
            continue
        # Skip nested expressions while collecting attribute names on this tag.
        attrs, depth = [], 0
        for t in re.finditer(r"[{}<>]|[\w$-]+\s*=", code[m.end():m.end()+4096]):
            if t[0] == "{":
                depth += 1
            elif t[0] == "}":
                depth -= 1
            elif not depth:
                if t[0] in ("<", ">"):
                    break
                attrs.append(t[0].rstrip("= "))
        use(m[1], "jsx", m.start(), attrs)
    for m in re.finditer(rf"(?<![\w$.])({JS_NAME}(?:\.{JS_NAME})*)\s*(?:<[^<>;\n]+>)?\s*\(", code):
        use(m[1], "call", m.start())

    areas = [m[1] for m in MODULE_PATH.finditer(rel)]
    if not areas and rel.endswith((".tsx", ".jsx", ".vue", ".svelte")) and "pages" in Path(rel).parts:
        areas = ["page"]
    if not areas and not re.search(r"(?:^|/)(?:utils?|shared|helpers?)\.[^.]+$", rel, re.I):
        return None
    symbols = []
    for m in EXPORT_DECL.finditer(code):
        symbols.append({"name": m[3], "export": "default" if m[1] else m[3], "kind": m[2]})
    for m in re.finditer(rf"\bexport\s+default\s+({JS_NAME})\s*(?=[;(\n]|$)", code):
        if m[1] not in ("function", "class", "async"):
            symbols.append({"name": m[1], "export": "default", "kind": "binding"})
    for m in re.finditer(r"\bexport\s*\{([^{}]+)\}", code):
        source = re.match(r"""\s*from\s*['"]([^'"]+)['"]""", text[m.end():])
        for name, exported in named_bindings(m[1]):
            entry = {"name": name, "export": exported, "kind": "binding"}
            if source and source[1] in resolved:
                entry.update(target=resolved[source[1]], target_export=name)
            symbols.append(entry)
    for m in re.finditer(rf"^\s*export\s+\*\s+from\s*['\"]([^'\"]+)['\"]", text, re.M):
        if m[1] in resolved and code[m.start():m.end()].strip().startswith("export"):
            symbols.append({"name": "*", "export": "*", "kind": "barrel", "target": resolved[m[1]]})
    for symbol in symbols:
        if symbol["kind"] == "binding" and "target" not in symbol and symbol["name"] in bindings:
            symbol["target"], symbol["target_export"] = bindings[symbol["name"]]
    methods = {m[1] for m in PUBLIC_MEMBER.finditer(code) if m[1] != "constructor"}
    methods.update(re.findall(rf"\bthis\.({JS_NAME})\s*=\s*(?:async\s+)?(?:function\b|\([^()]*\)\s*=>)", code))
    for obj in re.finditer(rf"\bexport\s+const\s+({JS_NAME})\s*=\s*\{{", code):
        for key, pos in object_members(code, obj.end()-1):
            if re.match(r"(?:async\s+)?(?:function\b|\([^()]*\)\s*=>)", code[pos:pos+160]):
                methods.add(obj[1] + "." + key)
        for key in re.findall(rf"(?:^|,)\s*(?:async\s+)?({JS_NAME})\s*\([^()]*\)\s*\{{", code[obj.end():].split("\n}", 1)[0], re.M):
            methods.add(obj[1] + "." + key)
    methods = sorted(methods)
    renderers = [m[1] for m in re.finditer(r"""@Renderer\s*\(\s*\{[^{}]*?\btype\s*:\s*['"]([\w.-]+)['"]""", text)
                 if code.startswith("@Renderer", m.start())]
    lifecycle = sorted(set(re.findall(r"\b(registerComponent|unRegisterComponent|unregisterComponent|componentDidMount|componentWillUnmount)\s*\(", code)))
    return {"areas": areas or [Path(rel).stem], "symbols": symbols, "methods": methods,
            "renderers": renderers, "lifecycle": lifecycle}


def component_candidates(root, sources, runtime, modules):
    definitions, usages = {}, {}
    registry, mounted, uses = {}, {}, {}
    paths = {item["path"] for item in sources
             if not re.search(r"(^|/)(__tests__|tests?|fixtures|mocks?)/|\.(test|spec)\.", item["path"], re.I)}
    consumers = {}
    java = {}
    imports = []
    for rel in sorted(paths):
        if not rel.endswith(WEB_EXTS + (".java",)):
            continue
        text = _read_hint_text(root / rel)
        if rel.endswith(".java"):
            package = re.search(r"^\s*package\s+([\w.]+)\s*;", text, re.M)
            if package:
                java.setdefault(package[1] + "." + Path(rel).stem, []).append(rel)
            if MODULE_PATH.search(rel):
                code = JS_SKIP.sub(" ", text)
                methods = sorted(set(re.findall(r"\bpublic\s+(?:static\s+)?(?:<[^>]+>\s+)?[\w.<>?, \[\]]+\s+(\w+)\s*\(", code)))
                if methods:
                    definitions[rel] = {"areas": ["java"], "symbols": [], "methods": methods,
                                        "renderers": [], "lifecycle": []}
            imports.extend((rel, name) for name in JAVA_IMPORT.findall(text))
            continue
        resolved = {}
        for ref in WEB_IMPORT.findall(text):
            if ref.startswith("@/") and "/src/" in "/" + rel:
                base = ("/" + rel).rsplit("/src/", 1)[0].lstrip("/")
                target = Path(base, "src", ref[2:])
            elif ref.startswith(("./", "../")):
                target = Path(rel).parent / ref
            else:
                continue
            key = Path(os.path.normpath(target)).as_posix()
            choices = [key] + [key + suffix + ext for suffix in ("", "/index") for ext in WEB_EXTS]
            matches = [candidate for candidate in choices if candidate in paths]
            if len(matches) == 1 and matches[0] != rel:
                consumers.setdefault(matches[0], set()).add(rel)
                resolved[ref] = matches[0]
        if not rel.endswith(".d.ts"):
            info = module_symbols(rel, text, resolved, usages)
            if info is not None:
                definitions[rel] = info
        if any(marker in text for marker in ("mapWnd", "mapObj", "getMapWindow", "ecity", "window", "globalThis", "$.")):
            runtime_hints(text, rel, resolved, registry, mounted, uses)
    for target, sites in usages.items():
        if any(site["kind"] == "jsx" for site in sites):
            definitions.setdefault(target, {"areas": ["jsx"], "symbols": [], "methods": [],
                                            "renderers": [], "lifecycle": []})
    for rel, info in sorted(definitions.items()):
        page = re.search(r"(?:^|/)pages/([^/]+)/", rel)
        modules.append({"path": rel, "importers": sorted(consumers.get(rel, ())), "directory": Path(rel).parent.as_posix(),
                        "page": page[1] if page else None, **info, "uses": usages.get(rel, [])})
    for name in sorted(registry.keys() | uses.keys()):
        callers = sorted(uses.get(name, ()))
        if name.startswith("window.") and name not in registry and not name.startswith("window._"):
            continue
        runtime.append({"name": name, "registrations": registry.get(name, []),
                        "usage_files": callers, "usage_count": len(callers)})
    for rel, name in imports:
        candidates = java.get(name) or java.get(name.rpartition(".")[0], [])
        if len(candidates) == 1 and candidates[0] != rel:
            consumers.setdefault(candidates[0], set()).add(rel)
    for rel in sorted(paths):
        refs = sorted(consumers.get(rel, ()))
        if SHARED_PATH.search(rel) or len(refs) >= 2 or rel in mounted or rel in definitions:
            yield {"path": rel, "importer_count": len(refs), "importers": refs, "mounted_as": sorted(mounted.get(rel, ()))}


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

    runtime, modules = [], []
    return {
        "component_candidates": list(component_candidates(root, categories.get("source_files", []), runtime, modules)),
        "component_modules": modules,
        "runtime_components": runtime,
        "behavior_candidates": list(behavior_candidates(root, categories.get("source_files", []))),
        "support_candidates": list(support_candidates(root, categories)),
        "extend_references": extend_refs,
        "zone_cfg_keys": zone_cfg_keys,
        "menu_tool_keys": menu_tool_keys,
        "route_summary": route_summary,
        "task_services": task_services,
        "proxy_prefixes": proxy_prefixes,
    }


DB_NAME = re.compile(r"数据库|数据字典|数据模型|表结构|库表|字段字典|database|schema|data[-_ ]?dictionary|erd\b", re.I)
DB_FORMATS = {'.doc', '.docx', '.md', '.markdown', '.txt', '.rst', '.adoc'}


def database_documents(root, files, output_dir, exclude):
    candidates = {f['path'] for f in files}
    # Only collect named original attachments from the output root, never numbered deliverables.
    folder = Path(output_dir).absolute() if output_dir else root / 'docs/knowledge'
    try:
        rel = folder.relative_to(root)
        if folder.resolve() == folder and folder.is_dir() and not folder.is_symlink():
            for p in folder.iterdir():
                if not p.is_symlink() and p.is_file() and not re.match(r'^\d{2}[-_. ]', p.name):
                    candidates.add((rel / p.name).as_posix())
    except (ValueError, OSError):
        pass
    return sorted(f for f in candidates if DB_NAME.search(f) and Path(f).suffix.lower() in DB_FORMATS
                  and not Path(f).name.startswith(('~$', '._'))
                  and not any(fnmatch.fnmatchcase(f, pattern) for pattern in exclude))


def database_text(path):
    import zipfile
    import xml.etree.ElementTree as ET
    import shutil
    if path.suffix.lower() == '.doc':
        if shutil.which('antiword'):
            cmd = ['antiword', str(path)]
        elif sys.platform == 'darwin' and shutil.which('textutil'):
            cmd = ['textutil', '-convert', 'txt', '-stdout', '-encoding', 'UTF-8', str(path)]
        else:
            raise ValueError('DOC converter unavailable')
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=45, check=True).stdout.decode('utf-8-sig')
    if path.suffix.lower() != '.docx':
        return path.read_text(encoding='utf-8-sig')
    with zipfile.ZipFile(path) as z:
        if z.getinfo('word/document.xml').file_size > 64 * 1024 * 1024:
            raise ValueError('oversized document')
        xml = z.read('word/document.xml')
    if b'<!DOCTYPE' in xml.upper():
        raise ValueError('unsupported DTD')
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    def text_of(node):
        return ''.join(t.text or '' for t in node.iter(ns + 't')).strip()
    lines = []
    for node in ET.fromstring(xml).find(ns + 'body'):
        if node.tag == ns + 'p':
            lines.append(text_of(node))
        elif node.tag == ns + 'tbl':
            for row in node.findall(ns + 'tr'):
                lines.append('\t'.join(text_of(c) for c in row.findall(ns + 'tc')))
    return '\n'.join(lines)


def read_database_files(root, paths):
    import zipfile
    import xml.etree.ElementTree as ET
    root = root.resolve()
    result = {}
    for name in paths:
        try:
            path = root / name
            if Path(name).is_absolute() or '..' in Path(name).parts or path.resolve() != path or not path.is_file():
                raise ValueError('invalid path')
            if path.suffix.lower() not in DB_FORMATS:
                raise ValueError('unsupported file')
            text = database_text(path)
            result[name] = {'status': 'available' if text.strip() else 'empty', 'text': text}
        except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError,
                zipfile.BadZipFile, ET.ParseError, TypeError, EOFError):
            result[name] = {'status': 'unreadable', 'text': ''}
    return result


def interface_document(directory):
    return "03-服务接口说明文档.md"


def document_sources(root, files, categories):
    """Bind reading records to source bytes. Discovery never implies review."""
    paths = {item["path"] for group in ("readme_files", "release_files", "help_docs", "deployment_docs")
             for item in categories[group]}
    for item in files:
        path = Path(item["path"])
        if path.suffix.lower() in {".md", ".markdown", ".mdx", ".rst", ".adoc"} or (
                path.suffix.lower() in {".txt", ".html", ".htm"}
                and DOC_ROOT_DIRS.intersection(part.lower() for part in path.parts[:-1])):
            paths.add(item["path"])
    sources = {}
    for name in sorted(paths):
        try:
            digest = hashlib.sha256()
            with (root / name).open("rb") as stream:
                for chunk in iter(lambda: stream.read(65536), b""):
                    digest.update(chunk)
            sources[name] = digest.hexdigest()
        except OSError:
            sources[name] = None
    return sources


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
    word_files = []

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
            if ext in {'.doc', '.docx'} and not (current / fname).is_symlink():
                word_files.append({'path': rel_name})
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
            if ext in {".md", ".markdown", ".mdx", ".rst", ".txt", ".html", ".adoc"}:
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
            if ext in {".md", ".markdown", ".mdx", ".rst", ".adoc"} or any(p in DOC_ROOT_DIRS for p in lower_parts):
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
    repos = (["."] if (root / ".git").exists() else []) + sorted(sub_repos)
    history = {rel: middleware_history(root / rel) for rel in repos}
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
        "1_详细设计文档": ["database_documents", "menu_files", "router_files", "zone_files", "service_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs", "openspec_specs", "build_files", "api_clues", "db_clues", "auth_clues"],
        "2_产品边界说明": ["entry_and_ai_docs", "docs", "openspec_specs", "openspec_active_changes"],
        "3_服务接口说明文档": ["service_files", "source_files", "api_clues", "docs", "openspec_specs"],
        "4_功能清单": ["menu_files", "router_files", "zone_files", "service_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs", "openspec_specs", "openspec_active_changes", "api_clues"],
        "5_帮助手册": ["help_docs", "readme_files", "source_files", "ui_clues", "entry_and_ai_docs", "docs"],
        "6_部署手册": ["deployment_docs", "readme_files", "deploy_files", "build_files", "entry_and_ai_docs", "docs"],
        "7_配置说明": ["zone_files", "init_files", "config_files", "source_files", "deploy_files", "docs"],
        "12_工程组件说明": ["component_candidates", "component_modules", "runtime_components", "source_files", "ui_clues", "service_files", "build_files", "docs"],
        "11_国产化支持清单": ["middleware_history", "docs", "deployment_docs", "readme_files", "release_files", "deploy_files", "build_files", "db_clues", "config_files", "source_files"],
        "8_版本更新说明": ["readme_files", "release_files", "openspec_archive", "git_tags"],
    }

    return {
        "database_documents": database_documents(root, file_candidates + word_files, output_dir, exclude),
        "file_candidates": file_candidates,
        "document_sources": document_sources(root, file_candidates, categories),
        "interface_document": interface_document(Path(output_dir) if output_dir else root / "docs/knowledge"),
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
        "middleware_history": history,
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
    for repo, history in data.get("middleware_history", {}).items():
        lines.append(f"- 中间件提交检索 `{repo}`（{history['status']}）：{len(history['matches'])} 条")
        for hit in history["matches"][:max_per_category]:
            summary = "、".join(name + " " + ", ".join(values)
                                 for name, values in hit["version_hints"].items())
            lines.append(f"  - {hit['date']} `{hit['commit'][:12]}` {summary or '国产中间件待核对'}")
    if data["git_tags"]:
        lines.append(f"- **最近 Git Tags**：{', '.join(data['git_tags'][:10])}")
    else:
        lines.append(f"- **Git Tags**：无（状态：`{data['git_tags_status']}`）")
    lines.append("")

    lines.append(f"- **扫描状态**：{data['scan_status']}；排除 {len(data['excluded'])} 项；异常 {len(data['scan_issues'])} 项。完整清单见 JSON 输出。")
    candidates = data["pre_extraction_hints"]["behavior_candidates"]
    if candidates:
        lines.append(f"## 行为候选及跳过项（{len(candidates)} 个文件，完整列表见 JSON）")
        for item in candidates[:max_per_category]:
            detail = item.get("skipped") or "、".join(f"{k} L{v}" for k, v in item["first_lines"].items())
            lines.append(f"- {item['path']}  {detail}")
    components = data["pre_extraction_hints"]["component_candidates"]
    if components:
        lines.append(f"## 工程组件候选（{len(components)} 个文件，直接导入线索见 JSON）")
        for item in sorted(components, key=lambda row: -row["importer_count"])[:max_per_category]:
            lines.append(f"- {item['path']}（{item['importer_count']} 个导入文件）")
    modules = data["pre_extraction_hints"]["component_modules"]
    if modules:
        lines.append(f"## 组件与方法目录（{len(modules)} 个文件，调用位置与属性见 JSON）")
        for item in modules[:max_per_category]:
            names = [symbol["name"] for symbol in item["symbols"]] + item["methods"]
            lines.append(f"- {item['path']}  {', '.join(names)}")
    runtime = data["pre_extraction_hints"]["runtime_components"]
    if runtime:
        lines.append("## 运行时组件线索（成员访问文件数，含注册处）")
        for item in sorted(runtime, key=lambda row: -row["usage_count"])[:max_per_category]:
            lines.append(f"- {item['name']}（{item['usage_count']} 个文件）")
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


def render_component_index(data):
    """Untruncated navigation aid for human/agent review outside the delivery directory."""
    lines = ["# 工程组件与方法索引", "", "路径从工程根目录起算。按定义目录分组，展开导出、注册和直接使用位置。行号基于本次扫描，间接调用需沿再导出入口核对。"]
    previous = None
    for item in data["pre_extraction_hints"]["component_modules"]:
        if item["directory"] != previous:
            previous = item["directory"]
            lines.extend(["", f"## `{previous}`"])
        lines.extend(["", f"### `{Path(item['path']).name}`", ""])
        if item["page"]:
            lines.append(f"- 所属页面 `{item['page']}`")
        for sym in item["symbols"]:
            label = sym["name"] if sym["name"] == sym["export"] else sym["name"] + " → " + sym["export"]
            if "target" in sym:
                label += " → " + sym["target"]
            lines.append(f"- 导出 `{label}`")
        for field, label in (("methods", "方法"), ("renderers", "渲染器"), ("lifecycle", "生命周期")):
            if item[field]:
                lines.append(f"- {label} " + "、".join(f"`{key}`" for key in item[field]))
        for use in item["uses"]:
            props = "  属性 " + "、".join(use["props"]) if use["props"] else ""
            lines.append(f"- `{use['file']}:{use['line']}`  `{use['export']} → {use['local']}`{props}")
        indirect = set(item["importers"]) - {use["file"] for use in item["uses"]}
        if indirect:
            lines.append("- 其他导入位置 " + "、".join(f"`{path}`" for path in sorted(indirect)))
        if not item["symbols"] and not item["methods"] and not item["uses"] and not item["importers"]:
            lines.append("- 目录候选，需查阅文件正文")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-platform codebase scanner for 10-block knowledge extraction.")
    parser.add_argument("project_root", nargs="?", default=".", help="Path to the target project root directory.")
    parser.add_argument("--format", choices=["markdown", "json", "components"], default="markdown", help="Output format.")
    parser.add_argument("--max-depth", type=int, default=0, help="Max depth; 0 means unlimited. Truncation is reported.")
    parser.add_argument("--max-per-category", type=int, default=40, help="Max files listed per category in markdown mode.")
    parser.add_argument("--out", help="Optional file path to write the scan output (UTF-8).")
    parser.add_argument("--exclude", action="append", default=[], help="Exclude relative path glob; repeatable.")
    parser.add_argument("--include-dir", action="append", default=[], help="Allow a normally excluded directory name.")
    parser.add_argument("--knowledge-dir", help="Custom knowledge output directory to exclude from sources.")
    parser.add_argument("--config-file", action="append", default=[], help="Exact local file resolved from cfg init/extend references; repeatable, never scans siblings.")
    parser.add_argument("--proxy-file", action="append", default=[], help="Explicit Nginx site .conf, including user-provided absolute files outside root. No sibling traversal.")
    parser.add_argument('--database-file', action='append', help='Read selected relative DOC/DOCX/Markdown into separate temporary JSON.')
    args = parser.parse_args()
    if args.max_depth < 0 or args.max_per_category < 1:
        parser.error("depth must be >= 0 and max-per-category must be >= 1")

    root = Path(args.project_root)
    if not root.exists() or not root.is_dir():
        print(f"ERROR: target directory does not exist: {root}", file=sys.stderr)
        return 1

    if args.database_file:
        result = read_database_files(root, args.database_file)
        output = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        result = scan_project(root, max_depth=args.max_depth, exclude=args.exclude, include_dirs={d.lower() for d in args.include_dir}, output_dir=args.knowledge_dir, config_files=args.config_file, proxy_files=args.proxy_file)
        if args.format == "components":
            output = render_component_index(result)
        elif args.format == "json":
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
