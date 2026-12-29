"""Rank local catalog entries. Only catalog labels are returned, never the query."""

import re
import unicodedata


_HAN = r"[\u3400-\u9fff]"
_HAN_SPACES = re.compile(rf"(?<={_HAN})\s+|\s+(?={_HAN})")
_DOI = re.compile(r"(?<![a-z0-9])10\.\d{4,9}/[a-z0-9(]")
# Treat 'can' as a protocol only in context, not as an English modal verb.
_CAN = re.compile(
    r"(?<![a-z0-9_])can(?:[\s_-]*(?:bus|fd|frames?|signals?|messages?|logs?|data|ids?)"
    r"(?![a-z0-9_])|(?:总线|信号|帧|协议|通道|数据|报文|采集|网络|通信|日志|解码))"
)


def _normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return _HAN_SPACES.sub("", " ".join(text.split()))


def _contains(text, term):
    if term == "can":
        return text == term or _CAN.search(text) is not None
    if term == "doi" and _DOI.search(text):
        return True
    # ASCII boundaries let e.g. "解码run.blf并画图" match BLF but not "blfs".
    left = r"(?<![a-z0-9_])" if term[0].isascii() and term[0].isalnum() else ""
    right = r"(?![a-z0-9_])" if term[-1].isascii() and term[-1].isalnum() else ""
    words = r"[\s_-]+".join(re.escape(word) for word in term.split())
    return re.search(left + words + right, text) is not None


def match_skills(query: str, skills: list[dict]) -> list[dict]:
    """Return candidates for the agent to assess, without downloading or running any."""
    text = _normalize(query)
    if not text:
        return []

    results = []
    for skill in skills:
        name = skill["name"]
        # An explicit name (including $name) outranks any number of keywords.
        if re.search(r"(?<![a-z0-9_-])\$?" + re.escape(name) + r"(?![a-z0-9_-])", text):
            results.append({"name": name, "score": 100, "matched": [name]})
            continue

        labels = [skill.get("title", ""), *skill["keywords"]]
        terms = sorted(((_normalize(s), s) for s in labels), key=lambda p: -len(p[0]))
        found = {}
        for term, label in terms:
            # Count each concept once, including nested aliases like IEEE / IEEE Xplore.
            if term and not any(term in longer for longer in found) and _contains(text, term):
                found[term] = label
        if found:
            # Favor phrases over isolated English acronyms or product names.
            score = sum(2 if " " in term or re.search(_HAN, term) else 1 for term in found)
            results.append({"name": name, "score": min(99, score), "matched": list(found.values())})

    return sorted(results, key=lambda item: (-item["score"], item["name"]))
