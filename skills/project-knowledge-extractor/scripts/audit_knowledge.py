#!/usr/bin/env python3
"""Cross-platform output auditor for project-knowledge-extractor.

Uses only Python 3 standard library. Compatible with Windows, macOS, and Linux.
Validates:
  1. Coverage hints for ten evidence-based knowledge documents.
  2. Validity of all relative Markdown links (including UTF-8/URL-encoded names).
  3. Absence of leaked local machine absolute paths, secrets/tokens, and private IPs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PureWindowsPath
import hashlib
import xml.etree.ElementTree as ET
from typing import Dict, List
from urllib.parse import unquote

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8-sig")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8-sig")
    except Exception:
        pass

REQUIRED_COMMON = []

OTHER_REQUIRED_BLOCKS = [
    "02-产品边界说明.md",
    "03-开放接口文档.md",
    "04-功能清单.md",
    "05-帮助手册.md",
    "06-部署手册.md",
    "07-配置说明.md",
    "08-版本更新说明.md",
    "11-国产化支持清单.md",
    "12-工程组件说明.md",
]

BLOCK_1_FILE = "01-详细设计文档.md"
BLOCK_1_DIR = "01-详细设计"


MD_LINK_RE = re.compile(r'!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+"[^"]*")?\)')
REF_DEF_RE = re.compile(r'^\s{0,3}\[([^\]]+)\]:\s*(<[^>]+>|\S+)', re.M)
REF_USE_RE = re.compile(r'!?\[([^\]]+)\]\[([^\]]*)\]')
DESIGN_SECTIONS = ("架构设计", "权限设计", "数据库设计", "功能设计", "接口设计")


def prose(content):
    return re.sub(r'<!--.*?-->', '', content, flags=re.S)


def body(content):
    return "\n".join(line for line in prose(content).splitlines()
                     if line.strip() and not line.lstrip().startswith('#'))


def headings(content):
    anchors = set()
    counts = {}
    for title in re.findall(r'^ {0,3}#{1,6}\s+(.+?)\s*#*$', prose(content), re.M):
        slug = re.sub(r'[^\w\- ]', '', title.lower()).replace(' ', '-')
        n = counts.get(slug, 0)
        counts[slug] = n + 1
        anchors.add(slug if not n else f"{slug}-{n}")
    anchors.update(re.findall(r'(?:id|name)=["\']([^"\']+)["\']', content))
    return anchors


def placeholder(value):
    value = value.strip().strip('"\'` ,;')
    return (not value or value.startswith(('<', '${', '{{', '%'))
            or value in {'null', 'None', 'true', 'false', 'REDACTED', '***', '****'})


ASSIGNMENT_RE = re.compile(r'(?i)(?:password|passwd|secret|token|api[_-]?key)["\']?\s*[:=]\s*(["\'][^"\']*["\']|[^\s,;]+)')
AUTH_HEADER_RE = re.compile(r'(?i)authorization["\']?\s*[:=]\s*["\']?(?:bearer|basic)\s+([^\s"\']+)')
CREDENTIAL_URL_RE = re.compile(r'\b[a-z][a-z0-9+.-]*://[^\s/:]+:([^\s@]+)@', re.I)
INTERNAL_HOST_RE = re.compile(r'\b[\w.-]+\.(?:internal|local|corp|lan)\b', re.I)

LOCAL_PATH_PATTERNS = [
    (re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[^/\s]+/"), "Unix本机绝对路径"),
    (re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]", re.IGNORECASE), "Windows本机绝对路径"),
]

SECRET_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "私钥内容"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "疑似 AWS Access Key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "疑似 GitHub Token"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "疑似 API Secret Key"),
]

PRIVATE_IP_RE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"
)


MERMAID_DIAGRAM_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "erDiagram",
    "stateDiagram-v2", "stateDiagram", "classDiagram", "mindmap",
    "gantt", "pie", "gitGraph", "journey", "timeline",
    "C4Context", "C4Container", "C4Component", "C4Dynamic",
    "quadrantChart", "requirementDiagram", "sankey-beta",
    "block-beta", "architecture-beta",
)

TRUNCATED_ANNOTATION_RE = re.compile(
    r"@(?:RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|ApiOperation|Operation)\s*\([^)\n]*$"
)
TRACE_DOCS = (BLOCK_1_FILE, "03-开放接口文档.md", "04-功能清单.md")
FEATURE_ID_RE = re.compile(r'(?:F\d+|(?:F|FEAT)-(?:[A-Z0-9_]+-)*\d+)')
API_ID_RE = re.compile(r'API-(?:[A-Z0-9_]+-)*\d+')
ENDPOINT_SYMBOL_RE = re.compile(r'\b[A-Z][A-Za-z0-9_]*(?:Controller|Service|Server)\b(?:\.[a-zA-Z_]\w*)?')
HTTP_ROUTE_RE = re.compile(r'\b(GET|HEAD|POST|PUT|DELETE|PATCH|OPTIONS|ANY)\s+(/[^\s|?#]*)')


def table_rows(navigation):
    '''Read named columns, retaining support for unheaded legacy rows.'''
    header = []
    lines = navigation.splitlines()
    for i, line in enumerate(lines):
        if not line.strip().startswith('|'):
            header = []
            continue
        cells = [c.strip().replace('`', '').strip('*') for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]
        if all(re.fullmatch(r':?-+:?', c) for c in cells):
            continue
        if i + 1 < len(lines) and re.fullmatch(r'\s*\|(?:\s*:?-+:?\s*\|)+\s*', lines[i + 1]):
            header = cells
            continue
        yield dict(zip(header, cells)), cells


SUPPORT_PRODUCTS = {
    "数据库": ("PG", "人大金仓", "海量", "达梦", "HopeDB", "Oracle", "SQLServer"),
    "中间件": ("东方通", "宝兰德", "普元"),
}


def check_support(content, filename, error):
    required = {(kind, name) for kind, names in SUPPORT_PRODUCTS.items() for name in names}
    for row, _ in table_rows(re.sub(r"(?ms)^ *```.*?^ *```.*?$", "", prose(content))):
        if "产品" not in row:
            continue
        pair = (row.get("类别"), row["产品"])
        required.discard(pair)
        version = row.get("支持版本", "")
        if (not version or version in {"-", "—"} or not row.get("适用模块与条件")
                or row.get("支持状态") not in {"已验证", "声明支持", "不支持", "待确认"}):
            error("invalid_support_row", filename, row["产品"] + " 缺少版本、有效状态或适用条件")
    for kind, name in sorted(required):
        error("missing_support_product", filename, f"缺少{kind} {name}")


def identifiers(value, pattern):
    parts = re.split(r'[\s,，、/;；]+', value.strip())
    if all(pattern.fullmatch(p) for p in parts):
        return set(parts)
    return set()


def trace_rows(navigation):
    for columns, cells in table_rows(navigation):
        # Ignore references in prose, TOC links and unrelated table columns.
        if columns and not any(re.search(r'编号|功能ID|接口ID|协议|路由|服务端|类名|请求路径|HTTP', h) for h in columns):
            continue

        def ids(key, pattern):
            for label in (key, key.replace("编号", "ID")):
                if label in columns:
                    return identifiers(columns[label], pattern)
            if columns and '编号' not in columns:
                return set()
            return set().union(*(identifiers(c, pattern) for c in cells))

        features = ids("功能编号", FEATURE_ID_RE)
        apis = ids("接口编号", API_ID_RE)
        line = ' '.join(cells)
        backend = [value for label, value in columns.items()
                   if any(h in label for h in ('服务端', '类名', '控制器', '实现方法', '最终服务'))]
        symbols = set(ENDPOINT_SYMBOL_RE.findall(' '.join(backend) if backend else line))
        route = HTTP_ROUTE_RE.search(columns.get("协议/路由", line))
        if not (features or apis or symbols or route or "接口编号" in columns or "功能编号" in columns or "接口ID" in columns):
            continue
        yield features, apis, symbols, route, columns, cells


def extract_feature_endpoints(navigation: str) -> Dict[str, set]:
    mapping = {}
    for features, apis, symbols, _, _, _ in trace_rows(navigation):
        for fid in features:
            if apis or symbols:
                mapping.setdefault(fid, set()).update(apis or symbols)
    return mapping


def trace_index(navigation, filename):
    pairs, contracts, proxies, unlinked = set(), {}, {}, 0
    for features, apis, symbols, route, columns, cells in trace_rows(navigation):
        proxy_classes = {s.split('.')[0] for s in symbols if s.startswith('Proxy') and 'Controller' in s}
        if proxy_classes:
            for fid in features:
                proxies.setdefault(fid, set()).update(proxy_classes)
        if len(features) > 1 and len(apis) > 1:
            unlinked += 1
            continue
        if features and apis:
            pairs.update((fid, api) for fid in features for api in apis)
        elif not ((features and not apis and {'纯前端', '无服务调用'} & set(cells))
                  or (apis and not features and {'无菜单调用', '无前端调用', '独立接口'} & set(cells))):
            if apis or '接口编号' in columns or '接口ID' in columns or ((features or filename == TRACE_DOCS[1]) and (symbols or route)) or (
                    '功能编号' in columns and any('服务端' in c for c in columns)):
                unlinked += 1
        # Never attribute a list of handlers to each individual API in a summary.
        if len(apis) > 1:
            continue
        keys = apis or features
        for key in keys:
            detail = contracts.setdefault(key, {})
            if route and apis:
                detail.setdefault("协议/路由", set()).add(route.groups())
            if apis and columns.get('服务键') not in (None, '', '-', '—'):
                detail.setdefault('服务键', set()).add(columns['服务键'])
            for symbol in symbols:
                cls, dot, _ = symbol.partition('.')
                if not dot:
                    continue
                role = re.search(r'(Controller|Service|Server)$', cls).group()
                detail.setdefault(role, set()).add(symbol)
    return pairs, contracts, proxies, unlinked


def cross_doc_consistency_issues(doc_navigations: Dict[str, str], counts=None):
    '''Compare actual associations, distinguishing missing evidence from conflicts.'''
    indices = {name: trace_index(doc_navigations.get(name, ''), name) for name in TRACE_DOCS}
    union = set().union(*(index[0] for index in indices.values()))
    known = {}
    for name, (pairs, contracts, proxies, unlinked) in indices.items():
        # Compare both directions. Strict subsets can be incomplete coverage.
        for fid, api in sorted(pairs):
            contracts.setdefault(fid, {}).setdefault('接口编号', set()).add(api)
            contracts.setdefault(api, {}).setdefault('功能编号', set()).add(fid)
        for fid, classes in proxies.items():
            contracts.setdefault(fid, {})['代理类'] = classes
        if counts is not None:
            counts[name] = len(pairs)
        missing = sorted(union - pairs)
        if unlinked or missing:
            sample = '、'.join(f'{fid}/{api}' for fid, api in missing[:4])
            yield "cross_doc_gap", name, (
                f"未解析关联 {unlinked} 行，缺少 {len(missing)} 组功能与接口关联" + (f"（如 {sample}）" if sample else ""))
        for key, fields in sorted(contracts.items()):
            for field, values in fields.items():
                if field in ('协议/路由', '服务键') and len(values) > 1:
                    yield 'cross_doc_inconsistency', name, f'{key} 对应多个{field}，请区分服务、环境与调用层级'
                for other, previous in known.get((key, field), []):
                    if field == '代理类' and values.isdisjoint(previous):
                        yield 'cross_doc_gap', name, f'{key} 的代理类与 {other} 不同，请核对具体入口与环境'
                    elif values.isdisjoint(previous):
                        yield 'cross_doc_inconsistency', name, f'{key} 的 {field} 与 {other} 冲突'
                    elif values != previous and field not in ('功能编号', '接口编号', '代理类'):
                        yield 'cross_doc_gap', name, f'{key} 的 {field} 与 {other} 只部分对应'
                known.setdefault((key, field), []).append((name, values))


def has_quick_index(navigation):
    section = re.search(r'^#{2,6}[ \t]+(?:[\d.]+[ \t]+)?快速索引[^\n]*\n(.*?)(?=^#{1,6}\s|\Z)',
                        navigation, re.M | re.S)
    if not section or section.start() >= 3000:
        return False
    targets = headings(navigation[section.end():])
    return any(unquote(link.group(1)[1:]) in targets
               for columns, cells in table_rows(section.group(1)) if columns
               for link in MD_LINK_RE.finditer(' '.join(cells)) if link.group(1).startswith('#'))


def inspect_mermaid_blocks(content):
    """Return (valid_count, issues) for all fenced mermaid blocks in content."""
    lines = prose(content).splitlines()
    valid_count = 0
    issues = []
    in_block = False
    fence = ""
    buf = []
    for line in lines:
        stripped = line.strip()
        if not in_block:
            m = re.match(r'^(`{3,}|~{3,})\s*mermaid\s*$', stripped, re.I)
            if m:
                in_block = True
                fence = m.group(1)
                buf = []
        else:
            if stripped.startswith(fence[0] * len(fence)) and set(stripped) == {fence[0]}:
                in_block = False
                meaningful = []
                for b in buf:
                    s = b.strip()
                    if not s or s.startswith("%%"):
                        continue
                    meaningful.append(s)
                if not meaningful:
                    issues.append("Mermaid 代码块为空")
                elif not any(meaningful[0].startswith(t) for t in MERMAID_DIAGRAM_TYPES):
                    issues.append("Mermaid 代码块首行缺少有效图型声明（如 flowchart/sequenceDiagram/erDiagram）")
                elif len(meaningful) < 2:
                    issues.append("Mermaid 代码块缺少节点或关系定义")
                else:
                    valid_count += 1
                buf = []
            else:
                buf.append(line)
    if in_block:
        issues.append("存在未闭合的 Mermaid 代码块围栏")
    return valid_count, issues


def quality_warnings(content, navigation, filename):
    """Detect raw-dump, missing-diagram, and structural quality anti-patterns."""
    valid_mermaid, _ = inspect_mermaid_blocks(content)
    doc_body = body(content)

    # 1. Core docs (01/06) with substantive length should include Mermaid diagrams
    if filename == BLOCK_1_FILE and len(doc_body) >= 1500 and valid_mermaid == 0:
        yield "missing_recommended_diagram", "详细设计文档篇幅较大但缺少 Mermaid 结构图/时序图/ER 图，建议按图示规范补充"
    if filename == "06-部署手册.md" and len(doc_body) >= 1500 and valid_mermaid == 0 and "不适用" not in doc_body:
        yield "missing_recommended_diagram", "部署手册篇幅较大但缺少部署架构与网络拓扑 Mermaid 图，建议按图示规范补充"
    if filename in {BLOCK_1_FILE, "04-功能清单.md", "07-配置说明.md", "12-工程组件说明.md"} and len(doc_body.encode('utf-8')) > 15 * 1024:
        if not has_quick_index(navigation):
            yield "missing_toc_index", f"{filename} 篇幅较大，建议在开头补充“快速索引”锚点表，便于按需分段跳读"

    # 2. Detect truncated multi-line route annotations dumped verbatim in 03
    if filename == "03-开放接口文档.md":
        truncated = 0
        raw_lines = prose(content).splitlines()
        for idx, line in enumerate(raw_lines):
            cleaned = line.strip().strip("|")
            cells = [c.strip().strip('` ') for c in re.split(r'(?<!\\)\|', cleaned)] if line.strip().startswith("|") else [cleaned.strip('` ')]
            matched = any(TRUNCATED_ANNOTATION_RE.search(c) for c in cells)
            if not matched:
                continue
            if line.strip().startswith("|"):
                truncated += 1
            else:
                nxt = raw_lines[idx + 1].strip() if idx + 1 < len(raw_lines) else ""
                if not nxt or nxt.startswith(("```", "~~~", "@", "public ", "private ", "protected ", "def ", "async ")):
                    truncated += 1
        if truncated >= 3:
            yield "truncated_annotation_dump", f"检测到 {truncated} 处疑似被截断的多行路由注解（如缺闭合括号），请勿直接倾倒未整理源码"

    # 3. High unresolved mapping ratio in 04
    if filename == "04-功能清单.md":
        total_rows = 0
        unresolved_rows = 0
        nav_lines = navigation.splitlines()
        for idx, line in enumerate(nav_lines):
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in re.split(r'(?<!\\)\|', line.strip().strip("|"))]
            if all(re.fullmatch(r':?-{3,}:?', c) for c in cells):
                continue
            nxt = nav_lines[idx + 1].strip() if idx + 1 < len(nav_lines) else ""
            if nxt.startswith("|") and all(re.fullmatch(r':?-{3,}:?', c.strip()) for c in nxt.strip("|").split("|")):
                continue
            total_rows += 1
            if "尚待解析" in line or "待解析" in line:
                unresolved_rows += 1
        if total_rows >= 10 and (unresolved_rows / total_rows) > 0.25:
            ratio = int(round(unresolved_rows * 100 / total_rows))
            yield "high_unresolved_mappings", f"功能清单有 {unresolved_rows}/{total_rows}（{ratio}%）行映射未解析，建议追踪多级注册表补全"

    # 4. High unlinked location ratio & high blank-meaning ratio in 07
    if filename == "07-配置说明.md":
        nav_lines = navigation.splitlines()
        in_location = False
        loc_level = 0
        loc_total = 0
        loc_unlinked = 0
        cfg_total = 0
        cfg_blank = 0
        desc_col = None
        for idx, line in enumerate(nav_lines):
            h = re.match(r'^ {0,3}(#{1,6})\s+(.+?)\s*#*$', line)
            if h:
                lvl = len(h.group(1))
                title = re.sub(r'[*_`]', '', h.group(2)).strip()
                if lvl <= loc_level:
                    in_location = False
                if "功能配置定位" in title:
                    in_location = True
                    loc_level = lvl
                desc_col = None
                continue
            if not line.strip().startswith("|"):
                desc_col = None
                continue
            cells = [c.strip().strip('`*') for c in re.split(r'(?<!\\)\|', line.strip().strip("|"))]
            if all(re.fullmatch(r':?-{3,}:?', c) for c in cells):
                continue
            nxt = nav_lines[idx + 1].strip() if idx + 1 < len(nav_lines) else ""
            is_hdr = nxt.startswith("|") and all(re.fullmatch(r':?-{3,}:?', c.strip()) for c in nxt.strip("|").split("|"))
            if is_hdr:
                desc_col = None
                if not in_location and any("配置项" in c or c in {"键", "字段", "参数"} for c in cells):
                    for ci, c in enumerate(cells):
                        if c in {"说明", "含义"}:
                            desc_col = ci
                            break
                continue
            if in_location:
                loc_total += 1
                if "未找到关联" in line:
                    loc_unlinked += 1
            elif desc_col is not None:
                cfg_total += 1
                val = cells[desc_col] if desc_col < len(cells) else ""
                if not val or val in {"-", "—", "无"}:
                    cfg_blank += 1
        if loc_total >= 10 and (loc_unlinked / loc_total) > 0.5:
            ratio = int(round(loc_unlinked * 100 / loc_total))
            yield "high_unlinked_configs", f"功能配置定位表有 {loc_unlinked}/{loc_total}（{ratio}%）行未关联菜单或 zone，请检查 extend 引用归属是否已回填"
        if cfg_total >= 20 and (cfg_blank / cfg_total) > 0.6:
            ratio = int(round(cfg_blank * 100 / cfg_total))
            yield "high_blank_config_descriptions", f"配置项表有 {cfg_blank}/{cfg_total}（{ratio}%）行说明为空，建议核实核心配置项含义并将纯 UI/样式嵌套块按对象级概括"

    # 5. Uncategorized long flat bullet lists in 08
    if filename == "08-版本更新说明.md":
        uncategorized_versions = []
        current_ver = None
        has_sub = False
        flat_bullets = 0
        for line in navigation.splitlines():
            h2 = re.match(r'^##\s+(.+?)\s*#*$', line)
            if h2:
                if current_ver and not has_sub and flat_bullets >= 12:
                    uncategorized_versions.append(current_ver)
                title = h2.group(1).strip()
                current_ver = None if "其他更新" in title else title
                has_sub = False
                flat_bullets = 0
                continue
            if re.match(r'^###\s+', line):
                has_sub = True
            elif current_ver and not has_sub and re.match(r'^\s*[-*]\s+\S', line):
                flat_bullets += 1
        if current_ver and not has_sub and flat_bullets >= 12:
            uncategorized_versions.append(current_ver)
        if uncategorized_versions:
            sample = "、".join(uncategorized_versions[:3])
            yield "uncategorized_changelog", f"版本章节（{sample} 等）包含大量未分类平铺条目，建议按“新增/调整/修复/升级说明”归类并去重"


def has_boundary_diagram(content, directory):
    """Check representation only. Rendering and relation semantics require Agent review."""
    if re.search(r"```mermaid\s*\n\s*(?:flowchart|graph)\s+(?:TB|TD|BT|LR|RL)\b[\s\S]*?```", prose(content)):
        return True
    for block in re.findall(r'<svg\b[\s\S]*?</svg>', prose(content), flags=re.I):
        try:
            svg = ET.fromstring(block)
            if svg.tag.split('}')[-1] == 'svg' and len(svg):
                return True
        except ET.ParseError:
            continue
    return False


def delivery_structure_issues(navigation):
    """Recognize extraction artifacts; semantic merging still needs Agent review.

    Input excludes comments and fenced examples. Product/dependency versions are
    allowed: only explicitly labelled skill versions and process headings fail.
    """
    titles = []
    lines = navigation.splitlines()
    for index, line in enumerate(lines):
        atx = re.match(r'^ {0,3}(#{1,6})\s+(.+?)\s*#*$', line)
        if atx:
            titles.append((len(atx.group(1)), atx.group(2)))
        elif index and re.fullmatch(r' {0,3}(?:=+|-+)\s*', line):
            previous = lines[index - 1].strip()
            if previous and not re.match(r'[#>|*-]', previous):
                titles.append((1 if line.strip().startswith('=') else 2, previous))
    if sum(level == 1 for level, _ in titles) > 1:
        yield 'multiple_document_titles', '每篇只保留一个主标题；请把拼接内容按业务主题合并'
    for _, title in titles:
        title = re.sub(r'[*_`]', '', title)
        title = re.sub(r'^\d+[.、]\s*', '', title).strip()
        if re.search(r'(?:技能\s*(?:版本)?|skill(?:\s+version)?|project-knowledge-extractor)\s*(?:[:：·-]\s*)?[vV]?\d+(?:\.\d+)+', title, re.I):
            yield 'skill_version_heading', '交付正文不能按技能版本组织章节；请合入原业务主题'
        if (re.search(r'知识(?:库)?(?:抽取|提取)报告', title)
                or re.match(r'^(?:抽取|提取)报告(?:$|[\s·:：（(])', title)
                or re.fullmatch(r'(?:本轮|本次)(?:抽取|提取|更新|补充|复核)(?:说明|记录|报告)?|范围与更新方式|增量(?:抽取|提取|更新)(?:记录|报告)', title)):
            yield 'extraction_process_heading', '抽取报告和执行轮次不属于知识正文；有效内容须分主题合并'
    if re.search(r'<a\b[^>]*\b(?:id|name)\s*=\s*[\"\']merged-\d+[\"\']', navigation, re.I):
        yield 'temporary_merge_anchor', '移除临时合并锚点，并将引用改为稳定的业务主题链接'


def editorial_issues(navigation, filename):
    """Flag known output artifacts, without rewriting prose or source examples."""
    lines = navigation.splitlines()
    in_config_location = False
    location_level = 0
    description_index = None
    for index, line in enumerate(lines):
        heading = re.match(r'^ {0,3}(#{1,6})\s+(.+?)\s*#*$', line)
        if heading:
            title = re.sub(r'[*_`]', '', heading.group(2))
            title = re.sub(r'^\d+[.、]\s*', '', title).strip()
            if re.search(r'已核对|已验证的.*语义|加载与生效规则|覆盖与依据|抽取缺口', title):
                yield 'editorial_process_heading', '删除核对过程章节，必要操作条件合入对应功能或配置项'
            if filename == '08-版本更新说明.md' and re.search(r'readme(?:\.md)?', title, re.I):
                yield 'readme_file_chapter', '合并全部工程 README 的更新，不按文件建立版本章节'
            level = len(heading.group(1))
            if level <= location_level:
                in_config_location = False
                description_index = None
            if filename == '07-配置说明.md' and '功能配置定位' in title:
                in_config_location = True
                location_level = level
        if re.match(r'^\s*(?:来源|依据|证据)(?:路径)?\s*[:：]', line) or re.search(r'已核对|工作区修改已纳入基线|依据(?:代码|源码)整理', line):
            yield 'editorial_provenance', '正文直接描述知识；删除来源、依据和核对旁注，证据留在临时记录'
        if not line.strip().startswith('|'):
            description_index = None
            continue
        cells = [c.strip().strip('`*') for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]
        if all(re.fullmatch(r':?-{3,}:?', cell) for cell in cells):
            continue
        next_line = lines[index + 1].strip() if index + 1 < len(lines) else ''
        is_header = next_line.startswith('|') and all(
            re.fullmatch(r':?-{3,}:?', cell.strip())
            for cell in next_line.strip('|').split('|'))
        if is_header and any(cell in {'来源', '依据', '证据', '核对状态'} for cell in cells):
            yield 'editorial_provenance', '移除过程来源及核对列，正文只保留使用信息'
        if filename == '07-配置说明.md':
            if is_header and any(cell == '功能编号' or re.match(r'(?i)^init(?:\b|注册|与|及)', cell) or re.search(r'(?i)url\s*候选', cell) or cell in {'加载顺序依据', '实际加载顺序依据'} for cell in cells):
                yield 'config_process_columns', '配置表去掉功能编号、init 注册、URL 候选及加载依据列'
            if in_config_location:
                if is_header:
                    description_index = cells.index('说明') if '说明' in cells else None
                    if description_index is None:
                        yield 'config_usage_description', '功能配置定位表需要说明列，填写菜单或 zone 功能用途'
                elif description_index is not None and (len(cells) <= description_index or not cells[description_index]):
                    yield 'config_usage_description', '文件说明不能为空，至少描述关联菜单或 zone 功能'
        if filename == '08-版本更新说明.md' and is_header and any(re.search(r'readme|文件版本|模块版本', cell, re.I) for cell in cells):
            yield 'readme_file_versions', '版本正文按工程归并，不输出 README 文件或模块版本表'


def check_feature_facts(path, documents, notices):
    """Check frozen phrases in the owning 01 section, never across features."""
    def gap(kind, detail):
        notices.append({"type": kind, "file": BLOCK_1_FILE, "detail": detail})

    records = json.loads(path.read_text(encoding="utf-8-sig"))["features"]
    if not isinstance(records, dict) or not records:
        raise ValueError("features")
    design = documents.get(BLOCK_1_FILE, "")
    sections = {}
    current = None
    for line in design.splitlines():
        if re.match(r"^#{1,4}\s", line):
            current = None
            heading = re.match(r"^####\s+(\S+)\s+\S", line)
            if heading and FEATURE_ID_RE.fullmatch(heading[1]):
                current = heading[1]
                if current in sections:
                    gap("duplicate_feature_section", current + " 实现章节重复")
                sections[current] = []
        elif current and not line.startswith("#"):
            sections[current].append(line.replace("`", ""))
    inventory = {fid for name, doc in documents.items() if name.startswith("04-")
                 for ids, *_ in trace_rows(doc) for fid in ids}
    for fid in sorted((inventory | set(sections)) - records.keys()):
        gap("feature_not_reviewed", fid + " 未纳入功能复核")
    allowed_traits = {"interaction", "calculation", "special", "permission", "lifecycle"}
    allowed_groups = allowed_traits | {"behavior", "initialization", "other"}
    for fid, item in records.items():
        if not FEATURE_ID_RE.fullmatch(fid) or not isinstance(item, dict):
            raise ValueError("feature")
        level = item["level"]
        if level not in ("L1", "L2", "L3"):
            raise ValueError("level")
        if fid not in inventory:
            gap("feature_index_gap", fid + " 缺少 04 功能索引")
        if fid not in sections:
            gap("feature_section_gap", fid + " 缺少 01 实现章节")
        required = {"behavior"}
        if level in ("L2", "L3"):
            required.add("interaction")
        if level == "L3":
            required.add("initialization")
        traits = item["traits"]
        if not isinstance(traits, list) or not set(traits) <= allowed_traits:
            raise ValueError("traits")
        facts = item["facts"]
        if not isinstance(facts, dict) or not set(facts) <= allowed_groups:
            raise ValueError("facts")
        for key in sorted(required | set(traits) | facts.keys()):
            phrases = facts.get(key, [])
            if not isinstance(phrases, list) or not all(isinstance(p, str) and p.replace("`", "").strip() for p in phrases):
                raise ValueError("phrases")
            if not phrases:
                gap("feature_depth_gap", f"{fid} 缺少 {key} 事实")
            for i, phrase in enumerate(phrases, 1):
                if not any(phrase.strip().replace("`", "") in line for line in sections.get(fid, [])):
                    gap("feature_fact_gap", f"{fid} {key} 第 {i} 条未匹配，请核对原意")


def component_review(scan_file, documents, output_dir):
    """Cross-check runtime names only. Never treat previous prose as source evidence."""
    rows = json.loads(Path(scan_file).read_text(encoding="utf-8-sig"))["pre_extraction_hints"]["runtime_components"]
    if not isinstance(rows, list):
        raise ValueError("runtime_components")
    name = "12-工程组件说明.md"
    others = {key: text for key, text in documents.items() if key.startswith(("01-", "03-", "04-"))}
    for path in output_dir.glob("09-*.md"):
        if path.is_file() and not path.is_symlink():
            others[path.name] = prose(path.read_text(encoding="utf-8-sig"))
    member = re.compile(r"(?<![\w$])([a-zA-Z_$][\w$]*\.[a-zA-Z_$][\w$]*)(?![\w$])")
    # Include overlapping names in chains such as $.ecity.mapWnd.popup.show.
    def members(text):
        text = text.replace("?.", ".").replace("getMapWindow()", "mapWnd")
        return {m[1] for m in re.finditer("(?=" + member.pattern + ")", text)}
    cited = {key: members(text) for key, text in others.items()}
    documented = members(documents.get(name, ""))
    gaps = []
    source_names = set()
    for row in rows:
        symbol = row["name"]
        source_names.add(symbol)
        if not member.fullmatch(symbol):
            raise ValueError("member")
        refs = sorted(key[:2] for key, names in cited.items() if symbol in names)
        if symbol in documented:
            continue
        mounted = any(item["kind"] == "instance" or item.get("implementation")
                      for item in row["registrations"])
        if refs or mounted or row["usage_count"] >= 5:
            gaps.append({"type": "runtime_component_gap", "file": name,
                         "detail": f"{symbol} 未匹配，访问文件 {row['usage_count']} 个，关联文档 " +
                                   ("、".join(refs) if refs else "无")})
    for symbol in sorted(set().union(*cited.values()) - documented - source_names):
        if symbol != "ecity.mapWnd" and symbol.startswith(("mapWnd.", "mapObj.", "ecity.", "window.__")):
            gaps.append({"type": "runtime_reference_gap", "file": name,
                         "detail": symbol + " 仅在既有知识中命中，请核实版本和源码"})
    return gaps


def review_documents(scan_file, log_file, project_root, documents, notices):
    def gap(name, detail):
        notices.append({"type": "document_review_gap", "file": name, "detail": detail})

    try:
        scan = json.loads(Path(scan_file).read_text(encoding="utf-8-sig"))
        sources = scan["document_sources"]
        if not isinstance(sources, dict):
            raise ValueError()
    except (OSError, ValueError, TypeError, KeyError):
        gap("document_sources", "扫描清单不可用，请重新生成 JSON")
        return None
    if scan.get("scan_status") != "PASS":
        gap("document_sources", "扫描不完整，覆盖统计仅限发现的资料")
    try:
        records = json.loads(Path(log_file).read_text(encoding="utf-8-sig")) if log_file else {}
        if not isinstance(records, dict):
            raise ValueError()
    except (OSError, ValueError, TypeError):
        gap("reading_log", "阅读记录不可用")
        records = {}
    stats = {"total": len(sources), "used": 0, "skipped": 0, "pending": 0}
    root = Path(project_root).resolve() if project_root else None
    if not root:
        gap("document_sources", "未指定工程根，无法复核当前来源")
    sections = {name: set(re.findall(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*$", prose(body), re.M))
                for name, body in documents.items()}
    for name, digest in sources.items():
        row = records.get(name)
        status = row.get("status") if isinstance(row, dict) else None
        stats["pending"] += 1
        if not digest:
            gap(name, "无法读取来源")
            continue
        if status not in ("used", "skipped"):
            gap(name, "资料存在未解决冲突" if status == "conflict" else
                "资料无法解析" if status == "unreadable" else "尚无完整阅读记录")
            continue
        if not isinstance(row.get("summary"), str) or not row["summary"].strip():
            gap(name, "缺少内容摘要或未采用原因")
            continue
        if digest != row.get("sha256"):
            gap(name, "阅读记录与扫描版本不符")
            continue
        if root:
            try:
                source = (root / name).resolve()
                source.relative_to(root)
                if not source.is_file() or source != root / name:
                    raise ValueError()
                with source.open("rb") as stream:
                    current = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(65536), b""):
                        current.update(chunk)
                if current.hexdigest() != digest:
                    gap(name, "扫描后来源已变化")
                    continue
            except (ValueError, OSError, RuntimeError):
                gap(name, "无法核对来源路径或内容")
                continue
        if status == "used":
            targets = row.get("targets")
            if not isinstance(targets, list) or not targets or not all(
                    isinstance(t, str) and "#" in t and t.split("#", 1)[1] in sections.get(t.split("#", 1)[0], ())
                    for t in targets):
                gap(name, "缺少有效的正文文件或章节标题")
                continue
        stats[status] += 1
        stats["pending"] -= 1
    return stats


def audit_directory(output_dir: Path, project_root=None, state_file=None, facts_file=None, component_scan=None, document_scan=None, reading_log=None) -> Dict:
    output_dir = output_dir.resolve()
    errors: List[Dict[str, str]] = []
    warnings: List[Dict[str, str]] = []

    def error(kind, file, detail):
        errors.append({"type": kind, "file": file, "detail": detail})

    required = {BLOCK_1_FILE, *OTHER_REQUIRED_BLOCKS}
    present = {p.name for p in output_dir.iterdir() if p.is_file()}
    notices = []

    def notice(kind, file, detail):
        notices.append({"type": kind, "file": file, "detail": detail})

    for name in sorted(required - present):
        notice("missing_file", name, "未生成，请在交付说明中简述原因")

    # Only the core documents share a schema. Keep leak checks on extra text.
    md_files = sorted(output_dir / name for name in required & present)
    links_checked = 0
    doc_navigations: Dict[str, str] = {}
    inspected_files = 0
    for md_path in sorted(output_dir.rglob("*")):
        rel_md = md_path.relative_to(output_dir).as_posix()
        core = rel_md in required
        if md_path.is_symlink():
            if core:
                error("output_link", rel_md, "输出不能用符号链接替代文件")
            continue
        if not core and (md_path.name.startswith("._") or "__MACOSX" in md_path.relative_to(output_dir).parts
                         or md_path.suffix.lower() not in {".md", ".json", ".svg", ".html"}):
            continue
        if not md_path.is_file():
            continue
        try:
            content = md_path.read_text(encoding="utf-8-sig", errors="strict" if core else "replace")
        except (OSError, UnicodeError):
            errors.append({"type": "read_error", "file": rel_md, "detail": "文件无法读取或不是 UTF-8"})
            continue

        inspected_files += 1
        for line_no, line in enumerate(content.splitlines(), start=1):
            # Check leaked local paths
            for pattern, label in LOCAL_PATH_PATTERNS:
                if pattern.search(line):
                    errors.append({
                        "type": "local_path_leak",
                        "file": f"{rel_md}:{line_no}",
                        "detail": f"检测到{label}（内容已隐藏）",
                    })

            # Check leaked secrets
            for pattern, label in SECRET_PATTERNS:
                if pattern.search(line):
                    errors.append({
                        "type": "secret_leak",
                        "file": f"{rel_md}:{line_no}",
                        "detail": f"检测到{label}",
                    })

            for pattern in (ASSIGNMENT_RE, AUTH_HEADER_RE, CREDENTIAL_URL_RE):
                if any(not placeholder(m.group(1)) for m in pattern.finditer(line)):
                    error("credential_value", f"{rel_md}:{line_no}", "疑似凭据值，请替换为占位符或核实；内容已隐藏")
            if INTERNAL_HOST_RE.search(line):
                error("internal_host", f"{rel_md}:{line_no}", "疑似内部域名；内容已隐藏")

            # Private IPs violate the output contract.
            ip_match = PRIVATE_IP_RE.search(line)
            if ip_match:
                errors.append({
                    "type": "private_ip",
                    "file": f"{rel_md}:{line_no}",
                    "detail": "检测到私网 IP；内容已隐藏",
                })

        if not core:
            continue
        if not body(content).strip():
            error("empty_doc", rel_md, "缺少正文；不能只交付标题或空文件")
        if rel_md == "02-产品边界说明.md" and not has_boundary_diagram(content, md_path.parent):
            notice("missing_boundary_diagram", rel_md, "需要直接嵌入 Mermaid 边界图或内联 SVG，不生成图形附件")
        if rel_md == "11-国产化支持清单.md":
            check_support(content, rel_md, notice)
        if rel_md == BLOCK_1_FILE:
            for section in DESIGN_SECTIONS:
                match = re.search(r'^##\s+(?:\d+[.、]?\s*)?' + section + r'[^\n]*\n(.*?)(?=^##\s|\Z)', prose(content), re.M | re.S)
                if not match or not body(match.group(1)).strip():
                    notice("missing_section", rel_md, "缺少有正文的章节：" + section)
        # Fenced code is evidence/example text, not Markdown navigation.
        navigation = re.sub(r'^\s*(`{3,}|~{3,}).*?^\s*\1\s*$', '', prose(content), flags=re.M | re.S)
        if md_path.suffix != ".md":
            navigation = ""
        else:
            doc_navigations[rel_md] = navigation
            _, mermaid_issues = inspect_mermaid_blocks(content)
            for detail in mermaid_issues:
                error("invalid_mermaid_diagram", rel_md, detail)
            for kind, detail in quality_warnings(content, navigation, rel_md):
                warnings.append({"type": kind, "file": rel_md, "detail": detail})
        for kind, detail in delivery_structure_issues(navigation):
            error(kind, rel_md, detail)
        for kind, detail in editorial_issues(navigation, rel_md):
            error(kind, rel_md, detail)
        definitions = {key.casefold(): value for key, value in REF_DEF_RE.findall(navigation)}
        for label, key in REF_USE_RE.findall(navigation):
            if (key or label).casefold() not in definitions:
                error("broken_reference", rel_md, "引用式链接没有定义")
        targets = [m.group(1) for m in MD_LINK_RE.finditer(navigation)] + list(definitions.values())
        for raw_target in targets:
            raw_target = raw_target.strip('<>')
            if raw_target.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            links_checked += 1
            target, _, anchor = raw_target.partition('#')
            decoded = unquote(target)
            if Path(decoded).is_absolute() or PureWindowsPath(decoded).drive or "\\" in decoded:
                error("nonportable_link", rel_md, "文档链接必须使用 POSIX 相对路径")
                continue
            resolved = md_path.parent / decoded if decoded else md_path
            # Check exact spelling even on case-insensitive filesystems.
            cursor = md_path.parent
            exact = True
            try:
                for part in Path(decoded).parts:
                    if part == '..':
                        cursor = cursor.parent
                    elif part != '.':
                        if part not in {child.name for child in cursor.iterdir()}:
                            exact = False
                            break
                        cursor = cursor / part
                if not exact or not resolved.exists():
                    error("broken_link", rel_md, "相对链接不存在或大小写不匹配")
                elif anchor and resolved.suffix.lower() == '.md':
                    if unquote(anchor) not in headings(resolved.read_text(encoding="utf-8-sig")):
                        error("broken_anchor", rel_md, "Markdown 标题锚点不存在")
            except (OSError, UnicodeError):
                error("link_read_error", rel_md, "无法读取链接目标")

    counts = {}
    for kind, file_name, detail in cross_doc_consistency_issues(doc_navigations, counts):
        if file_name not in doc_navigations:
            continue
        if kind == 'cross_doc_gap':
            warnings.append({"type": kind, "file": file_name, "detail": detail})
        else:
            error(kind, file_name, detail)

    if component_scan is not None:
        try:
            notices.extend(component_review(component_scan, doc_navigations, output_dir))
        except (OSError, ValueError, KeyError, TypeError):
            notices.append({"type": "invalid_component_scan", "file": "12-工程组件说明.md",
                            "detail": "组件扫描记录缺失或格式错误，跳过运行时对账"})
    if facts_file is not None:
        facts_path = Path(facts_file).resolve()
        if output_dir in facts_path.parents or facts_path == output_dir:
            error("facts_in_output", facts_path.name, "功能事实清单须保存在交付目录外")
        else:
            try:
                check_feature_facts(facts_path, doc_navigations, notices)
            except (OSError, ValueError, KeyError, TypeError):
                warnings.append({"type": "invalid_feature_facts", "file": facts_path.name,
                                 "detail": "功能事实清单缺失或格式错误"})

    # Semantic review is recorded by the Agent; never inferred from file size.
    if state_file is not None:
        state_path = Path(state_file).resolve()
        try:
            if state_path == output_dir or output_dir in state_path.parents:
                error("state_in_output", state_path.name, "复核记录必须位于交付目录外")
            state = json.loads(state_path.read_text(encoding="utf-8-sig"))
            pages = state["pages"]
            if not isinstance(pages, dict):
                raise ValueError("pages")
            for name in [BLOCK_1_FILE] + OTHER_REQUIRED_BLOCKS:
                if name not in doc_navigations:
                    continue
                page = pages.get(name, {})
                if (page.get("status") not in {"complete", "not_applicable"}
                        or page.get("review") != "PASS" or not page.get("evidence")
                        or not page.get("summary")):
                    warnings.append({"type": "coverage_gap", "file": name, "detail": "缺少完整覆盖状态、证据或语义复核记录"})
                digest = hashlib.sha256((output_dir / name).read_bytes()).hexdigest() if (output_dir / name).is_file() else None
                if page.get("output_sha256") != digest or digest is None:
                    warnings.append({"type": "stale_review", "file": name, "detail": "复核记录未绑定当前文件内容"})
                for evidence in page.get("evidence", []):
                    if not isinstance(evidence, dict) or not evidence.get("path") or not evidence.get("sha256"):
                        raise ValueError("evidence")
                    path = evidence["path"]
                    if Path(path).is_absolute() or PureWindowsPath(path).drive or "\\" in path or '..' in Path(path).parts:
                        raise ValueError("relative evidence path")
                    if project_root:
                        source = (Path(project_root).resolve() / path).resolve()
                        source.relative_to(Path(project_root).resolve())
                        generated_roots = {output_dir, Path(project_root).resolve() / "docs/knowledge", Path(project_root).resolve() / "docs/project-knowledge"}
                        if any(g == source or g in source.parents for g in generated_roots):
                            raise ValueError("generated evidence")
                        if hashlib.sha256(source.read_bytes()).hexdigest() != evidence["sha256"]:
                            warnings.append({"type": "stale_source", "file": name, "detail": "来源已变化，需要重新抽取"})
            if state.get("scan_status") != "PASS" or state.get("unresolved"):
                warnings.append({"type": "scan_gap", "file": state_path.name, "detail": "扫描或冲突处理仍有缺口"})
            if not project_root:
                warnings.append({"type": "unverified_sources", "file": state_path.name, "detail": "未指定 --project-root，未检查来源哈希"})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            warnings.append({"type": "review_state_missing_or_invalid", "file": state_path.name, "detail": "缺少有效来源与语义复核状态；结构检查不能证明提取完成"})
    coverage = None
    if document_scan or reading_log:
        coverage = review_documents(document_scan, reading_log, project_root, doc_navigations, notices)
    scope = "structure_and_review_records" if state_file else "structure"
    if facts_file is not None:
        scope += "_and_feature_facts"
    elif not state_file and not (document_scan or reading_log or component_scan):
        scope += "_only"
    if component_scan is not None:
        scope += "_and_runtime_components"
    if document_scan or reading_log:
        scope += "_and_document_records"
    status = "FAIL" if errors else ("PARTIAL" if warnings else "PASS")
    return {
        "status": status,
        "validation_scope": scope,
        "document_coverage": coverage,
        "semantic_review": "external_records_checked" if state_file else "not_checked",
        "output_dir": output_dir.name,
        "markdown_files_checked": len(md_files),
        "files_checked_for_sensitive_data": inspected_files,
        "relative_links_checked": links_checked,
        "feature_api_pairs": counts,
        "notices": notices,
        "notice_count": len(notices),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def render_markdown(report: Dict) -> str:
    lines = [
        f"# 知识产物审计结果：{report['status']}",
        "",
        f"- **检查目录**：`{report['output_dir']}`",
        f"- **检查 Markdown 文件数**：{report['markdown_files_checked']}",
        f"- **校验相对链接数**：{report['relative_links_checked']}",
        f"- **错误数**：{report['error_count']} | **告警数**：{report['warning_count']}",
        "",
    ]
    coverage = report.get("document_coverage")
    if coverage is not None:
        lines.append("工程资料共 {total} 篇，采用 {used} 篇，已读未采用 {skipped} 篇，待核对 {pending} 篇。".format(**coverage))
    lines.append("功能与接口关联数 " + "，".join(f"{name[:2]} 共 {n} 组" for name, n in report["feature_api_pairs"].items()))
    if report["notices"]:
        lines.append("## 提取提示（不影响交付）")
        for item in report["notices"]:
            lines.append(f"- {item['file']}：{item['detail']}")
    if report["errors"]:
        lines.append("## 错误（必须修复）")
        lines.append("")
        for err in report["errors"]:
            lines.append(f"- `[{err['type']}]` `{err['file']}`: {err['detail']}")
        lines.append("")
    if report["warnings"]:
        lines.append("## 告警（建议核对）")
        lines.append("")
        for warn in report["warnings"]:
            lines.append(f"- `[{warn['type']}]` `{warn['file']}`: {warn['detail']}")
        lines.append("")
    if not report["errors"] and not report["warnings"]:
        lines.append("已配置规则通过；复核范围见 validation_scope，结构 PASS 不代表语义完整。")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit extracted 10-block project knowledge documents.")
    parser.add_argument("output_dir", help="Path to the extracted knowledge directory.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    parser.add_argument("--project-root", help="Verify evidence paths and hashes against the project root.")
    parser.add_argument("--state-file", help="Optional review state outside the output directory; omitted means structural audit only.")
    parser.add_argument("--facts-file", help="External JSON containing feature levels, traits and expected phrases.")
    parser.add_argument("--document-scan", help="Scan JSON listing source documents.")
    parser.add_argument("--reading-log", help="External reading records keyed by source path.")
    parser.add_argument("--component-scan", help="Scanner JSON for nonblocking runtime component coverage checks.")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    if not out_dir.exists() or not out_dir.is_dir():
        print(f"ERROR: output directory does not exist: {out_dir}", file=sys.stderr)
        return 1

    report = audit_directory(out_dir, project_root=args.project_root, state_file=args.state_file, facts_file=args.facts_file, component_scan=args.component_scan, document_scan=args.document_scan, reading_log=args.reading_log)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return {"PASS": 0, "FAIL": 1, "PARTIAL": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
