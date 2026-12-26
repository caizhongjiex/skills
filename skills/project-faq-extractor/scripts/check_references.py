"""Offline check for FAQ references before delivery."""
import re
import sys
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote


def unsafe_references(content, page, directory):
    """Check local references before opening targets, including non-core documents."""
    from html import unescape
    root = directory.resolve()
    target_re = re.compile(
        r"""(?:\]\(\s*|^\s{0,3}\[[^\]]+\]:\s*|<[^>]*?\b(?:href|src)\s*=\s*["']?)(<[^>]+>|[^"'\s)>]+)""", re.I)
    for n, line in enumerate(content.splitlines(), 1):
        decoded = unescape(line)
        for _ in range(4):
            value = unquote(decoded)
            if value == decoded:
                break
            decoded = value
        if re.search(r"\.{2,}[\\/]", decoded):
            yield n, "outside_knowledge"
            continue
        for m in target_re.finditer(line):
            value = unescape(m[1].strip("<>"))
            if value.lower().startswith(("https://", "http://", "mailto:", "tel:", "#", "data:")):
                continue
            for _ in range(4):
                value = unquote(value)
            value = value.split("#", 1)[0].split("?", 1)[0]
            if not value:
                continue
            try:
                if (value.lower().startswith("file:") or PureWindowsPath(value).drive
                        or "\\" in value or Path(value).is_absolute()):
                    yield n, "nonportable_link"
                    break
                if not (page.parent / value).resolve().is_relative_to(root):
                    yield n, "outside_knowledge"
                    break
            except (ValueError, RuntimeError, OSError):
                yield n, "outside_knowledge"
                break


if __name__ == "__main__":
    page = Path(sys.argv[1]).absolute()
    if page.is_symlink():
        sys.exit("FAQ 文件不能是符号链接")
    errors = list(unsafe_references(page.read_text(encoding="utf-8-sig"), page, page.parent))
    if errors:
        sys.exit("\n".join(f"{page.name}:{n} {kind}" for n, kind in errors))
