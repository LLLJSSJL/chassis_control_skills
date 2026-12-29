"""Catch common accidental disclosures before publishing a text file."""
import re
from pathlib import PureWindowsPath


_PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----")
_TOKEN = re.compile(
    r"(?<![\w-])(?:gh[pousr]_[\w]{30,}|github_pat_[\w]{40,}|sk-(?:proj-)?[\w-]{24,}"
    r"|AKIA[A-Z0-9]{16}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,})"
)
_HOME = re.compile(
    r"(?i)(?:[a-z]:[/\\]+(?:Users|Documents and Settings)[/\\]+|(?<![\w./:])/(?:Users|home)/)"
    r"(?!(?:public|default|all users|shared)(?:[/\\]|$))[\w@.-]+(?: [\w@.-]+)*(?=[/\\]|$|['\"])"
)
_CREDENTIAL = re.compile(
    r"""(?ix)(?<![a-z0-9])(?:password|passwd|pwd|api[_ -]?key|access[_-]?key(?:[_-]?id)?"""
    r"""|secret(?:[_-]?key)?|token|jsessionid|session[_-]?id|cookie|密码|密钥|令牌)"""
    r"""(?![a-z0-9_])['"]?\s*(?::=|=(?!=)|[:：])\s*"""
    r"""(?:"([^"]+)"|'([^']+)'|([^\s,;#'"\]}]+))"""
)
_AUTH = re.compile(r"""(?i)\b(?:Bearer|Authorization['"]?\s*:\s*['"]?Basic)\s+([a-z0-9._+/=-]{12,})""")
_REFERENCE = re.compile(
    r"(?ix)(?:none|null|true|false|str|bytes|password|passwd|token|secret|redacted|changeme"
    r"|(?:your|replace|example|dummy|sample|placeholder)(?:[-_ ].*)?|x{3,}|[*•.]+"
    r"|<[^>]*>?|\$(?:(?:env:)?[a-z_]\w*|\{.*)|%[a-z_]\w*%|\{.*|\[redacted\]?"
    r"|你的(?:密码|密钥|令牌))"
)


def _literal(match: re.Match) -> bool:
    quoted, single, bare = match.groups()
    value = (quoted or single or bare).strip()
    if not value or _REFERENCE.fullmatch(value):
        return False
    # Function calls, environment lookups and ordinary variable references.
    if bare and (re.search(r"[(\[]", bare) or bare.startswith(("#", "//"))):
        return False
    if bare and re.fullmatch(r"(?:process\.env\.|self\.|args\.|config\.)[A-Za-z_]\w*", bare):
        return False
    return not (bare and re.fullmatch(r"[A-Z_]*(?:KEY|TOKEN|PASSWORD|SECRET)", bare))


def check_public_text(relative_path: str, text: str) -> None:
    """Raise without echoing the matching line, credential or source directory."""
    for number, line in enumerate(text.splitlines(), 1):
        if _PRIVATE_KEY.search(line):
            issue = "私钥"
        elif _TOKEN.search(line) or any(not _REFERENCE.fullmatch(s) for s in _AUTH.findall(line)):
            issue = "访问令牌"
        elif _HOME.search(line):
            issue = "个人目录"
        elif any(_literal(match) for match in _CREDENTIAL.finditer(line)):
            issue = "明文凭据或 Cookie"
        else:
            continue
        raise ValueError(f"{PureWindowsPath(relative_path).name}:{number}: {issue}")
