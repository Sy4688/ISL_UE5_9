"""Offline lesson intake and review. Interpreter gloss is supplied, never inferred from English."""
import hashlib
import html
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import isl_schedule as S

MAX_BYTES = 4 * 1024 * 1024
MAX_CUES = 10000
MAX_EVENTS = 50000
MAX_CUE = 4096
MAX_TIME_MS = 24 * 3600 * 1000
STAMP = re.compile(r"(?:(\d{1,2}):)?(\d{2}):(\d{2})[,.](\d{1,3})")
TOKEN = re.compile(r"[-−+]?\d+(?:[.,:/-]\d+)+|[-−+]\d+|[^\W_]+(?:['’][^\W_]+)*|_|[^\s\w.,;:!?…‘’“”'\"()\[\]{}\-–—]")
TOPICS = {
    11: "this that", 12: "these those this that", 13: "this that these those",
    16: "this that these those", 17: "a an the", 20: "a an the in on under",
}
MODES = ("bilingual", "gloss", "english", "vtt")


class CueError(ValueError):
    def __init__(self, number, code, detail):
        self.number, self.code = number, code
        super().__init__(f"Cue {number} [{code}] {detail}")


def _ms(value, number, vtt):
    m = STAMP.fullmatch(value.strip())
    if not m or (not vtt and m[1] is None) or int(m[2]) >= 60 or int(m[3]) >= 60:
        raise CueError(number, "TIME", "Check hours, minutes, seconds and milliseconds.")
    return ((int(m[1] or 0) * 60 + int(m[2])) * 60 + int(m[3])) * 1000 + int(m[4].ljust(3, '0'))


def parse(text, mode):
    """Return ordered cue records with half-open times in ms. Never repair a bad source in place."""
    if mode not in MODES:
        raise ValueError("Select bilingual, gloss, english or vtt input explicitly.")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise CueError(0, "SIZE", "Split subtitle input at 4 MiB.")
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    groups = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text.strip("\n"))
    vtt = mode == "vtt"
    if vtt:
        if not re.match(r"^WEBVTT(?:[ \t\n]|$)", groups[0]) or "-->" in groups.pop(0):
            raise CueError(0, "HEADER", "Supply a WebVTT header and a blank line.")
    cues, seen = [], set()
    for group in groups:
        lines = group.splitlines()
        if not lines or not group.strip():
            continue
        if vtt and re.match(r"^(NOTE|STYLE|REGION)(?:[ \t]|$)", lines[0]):
            continue
        stamps = [i for i, line in enumerate(lines) if "-->" in line]
        if not stamps or stamps[0] > 1 or (stamps[0] and not vtt and not lines[0].strip().isdigit()):
            raise CueError(len(cues)+1, "STRUCTURE", "Place the optional cue ID before its timestamp and text after it.")
        identifier = lines[0].strip() if stamps[0] else None
        for k, pos in enumerate(stamps):
            number = len(cues) + 1
            if number > MAX_CUES:
                raise CueError(number, "LIMIT", "Split the lesson into smaller inputs.")
            start, _, tail = lines[pos].partition("-->")
            end = tail.strip().split(maxsplit=1)
            if not end or (len(end) > 1 and not vtt):
                raise CueError(number, "TIME", "Check the end timestamp.")
            a, b = _ms(start, number, vtt), _ms(end[0], number, vtt)
            if not 0 <= a < b <= MAX_TIME_MS:
                raise CueError(number, "INTERVAL", "Expected a positive duration within 24 hours.")
            stop = stamps[k+1] if k+1 < len(stamps) else len(lines)
            body = lines[pos+1:stop]
            next_id = None
            # No blank separator. Only consume a sequential counter with a complete preceding body.
            if k+1 < len(stamps) and body and body[-1].strip().isdigit():
                if (identifier and identifier.isascii() and identifier.isdigit() and len(identifier) < 9
                        and body[-1].strip() == str(int(identifier)+1)
                        and len(body) > (2 if mode == "bilingual" else 1)):
                    next_id = body.pop().strip()
                else:
                    raise CueError(number, "COUNTER", "Ambiguous numeric text. Add a blank cue separator.")
            cue_id = identifier or str(number)
            identifier = next_id
            if cue_id in seen or len(cue_id) > 128:
                raise CueError(number, "ID", "Use unique short cue IDs.")
            seen.add(cue_id)
            raw = "\n".join(body)
            if not raw.strip() or len(raw) > MAX_CUE:
                raise CueError(number, "TEXT", "Provide 1 to 4096 characters per cue.")
            issues = []
            english, gloss = raw, ""
            if mode == "gloss":
                english, gloss = "", raw
            elif mode == "bilingual":
                if len(body) < 2:
                    issues.append("missing-gloss")
                else:
                    english, gloss = "\n".join(body[:-1]), body[-1]
                    if body[-2].strip() == gloss.strip() and len(body) > 2:
                        issues.append("duplicate-gloss-line")
            elif vtt:
                english = html.unescape(re.sub(r"<[^>\n]*>", "", raw))
            if cues and a < cues[-1]["endMs"]:
                issues.append("overlap")
            cues.append(dict(id=cue_id, position=number, startMs=a, endMs=b, sourceText=english,
                             sourceLanguage="en", glossText=gloss, issues=issues))
    if not cues:
        raise CueError(0, "EMPTY", "Supply at least one cue.")
    return cues


def read(path, mode):
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise CueError(0, "SIZE", "Split subtitle input at 4 MiB.")
    data = path.read_bytes()
    return parse(data.decode("utf-8-sig"), mode), hashlib.sha256(data).hexdigest()


def align(english, gloss):
    """Separate tracks require matching time intervals. Do not assume row order."""
    tracks = {(c["startMs"], c["endMs"]): c for c in gloss}
    if len(tracks) != len(gloss) or len(english) != len(gloss):
        raise CueError(0, "ALIGN", "Align the two tracks before importing.")
    result = []
    for c in english:
        other = tracks.pop((c["startMs"], c["endMs"]), None)
        if not other or not other["glossText"]:
            raise CueError(c["position"], "ALIGN", "Align this English cue with timed gloss.")
        result.append(dict(c, glossText=other["glossText"], glossId=other["id"]))
    return result


def runtime_key(key):
    return re.sub("[^a-z0-9]", "", key.lower()) or "comma"


def dictionary(index, available):
    """Validate selected variants only. Missing files must not influence matching."""
    marks, paths = {}, {}
    names = set()
    for key, entry in index.items():
        clip = entry["clips"][entry["use"]]
        path = clip["path"]
        if not re.fullmatch(r"/Game/Signs/Clips/\w+", path):
            raise ValueError("Invalid dictionary package")
        if not available(path):
            continue
        m = tuple(clip[field] for field in "m0 s0 c0 c1 d0 m1 length".split())
        if not (0 <= m[0] <= m[1] <= m[2] < m[3] <= m[4] <= m[5] <= m[6] < 3600):
            raise ValueError(f"Invalid clip marks for {key}")
        if runtime_key(key) in names:
            raise ValueError(f"Duplicate sign key {key}")
        names.add(runtime_key(key))
        marks[key], paths[key] = m, path
    return marks, paths


def _lookup(words, i, keys, width):
    for size in range(width, 0, -1):
        phrase = " ".join(words[i:i+size])
        variants = [phrase, S.ALIASES.get(phrase), phrase.replace("'", ""), S.NUMBER_WORDS.get(phrase)]
        if size == 1 and len(phrase) > 3 and phrase.isascii() and phrase.isalpha():
            variants.extend(phrase[:-len(end)] for end in ("s", "es") if phrase.endswith(end))
        for key in variants:
            if key and key in keys:
                return size, [key], "direct" if key == phrase else "alias"
    word = words[i]
    if word in S.NUMBER_DIGITS:
        digits = list(S.NUMBER_DIGITS[word])
        unit = S.NUMBER_WORDS.get(words[i+1]) if width > 1 else None
        if digits[1] == "0" and unit and len(unit) == 1 and unit != "0":
            return 2, [digits[0], unit], "digits"
        return 1, digits, "digits"
    return 1, [], "unknown"


def resolve(text, keys, protected, counts, exemptions):
    """Offsets are half-open code point indices into the original gloss, never normalized text."""
    tokens = list(TOKEN.finditer(text))
    words = [unicodedata.normalize("NFC", t[0]).lower().replace("’", "'") for t in tokens]
    units = []
    i = 0
    while i < len(words):
        word = words[i]
        width = 1
        while width < 3 and i+width < len(words):
            if not text[tokens[i+width-1].end():tokens[i+width].start()].isspace():
                break
            width += 1
        size, matched, kind = _lookup(words, i, keys, width)
        reason = ""
        if not matched:
            chars = word.replace("'", "")
            if word in exemptions and word not in protected:
                kind, reason = "exempt", "lesson-general-word"
            elif not re.fullmatch("[a-z0-9]+", chars):
                kind, reason = "unresolved", "unsupported-text"
            elif len(chars) > S.FINGERSPELL_MAX:
                kind, reason = "unresolved", "spelling-too-long"
            else:
                matched = list(chars)
                kind = "digits" if chars.isdigit() else "spell"
                if not chars.isalpha() and not chars.isdigit():
                    kind = "mixed"
        if any(k not in keys for k in matched):
            kind, matched, reason = "unresolved", [], "missing-letter-or-digit"
        if kind == "spell" and len(matched) > S.SHORT_WORD:
            stem = word[:-1] if word.endswith("s") else word
            if counts[stem] >= S.FULL_SPELLINGS and word not in protected:
                matched, kind, reason = matched[:1], "initial", "already-spelled-twice"
            counts[stem] += 1
        start, end = tokens[i].start(), tokens[i+size-1].end()
        units.append(dict(start=start, end=end, text=text[start:end], lookup=" ".join(words[i:i+size]),
                          kind=kind, keys=matched, reason=reason, protected=word in protected))
        i += size
    return units


def prepare(path, marks, mode, number=None, bounds=None, protect=(), gloss_file=None):
    """Build an inspectable draft. An excerpt is a standalone lesson with fresh spelling history."""
    cues, revision = read(path, mode)
    if gloss_file:
        if mode not in ("english", "vtt"):
            raise ValueError("Use a separate gloss file with English input only.")
        track, track_revision = read(gloss_file, "gloss")
        cues = align(cues, track)
        revision = hashlib.sha256((revision+track_revision).encode()).hexdigest()
    if bounds:
        first, last = bounds
        if not 1 <= first <= last <= len(cues):
            raise CueError(first, "RANGE", "Use inclusive cue positions within the lesson.")
        cues = cues[first-1:last]
    manual = mode in ("gloss", "bilingual") or bool(gloss_file)
    protected = set(TOPICS.get(number, "").split()) | {w.lower() for w in protect}
    exemptions = S.SKIP_WORDS if number in range(1, 25) else set()
    counts, kinds = Counter(), Counter()
    initials = defaultdict(set)
    blocks, resolved = [], []
    total = 0
    for c in cues:
        text = c["glossText"]
        units = resolve(text, marks, protected, counts, exemptions)
        c["units"] = units
        if manual and not units and "missing-gloss" not in c["issues"]:
            c["issues"].append("empty-gloss")
        events = []
        for unit in units:
            kind = unit["kind"]
            kinds[kind] += 1
            if kind == "unresolved":
                c["issues"].append(unit["reason"])
            if kind == "initial" or (kind == "spell" and len(unit["keys"]) > S.SHORT_WORD and not unit["protected"]):
                initials[unit["keys"][0]].add(unit["lookup"].removesuffix("s"))
            if kind == "exempt":
                events.append((unit["lookup"], None, "skip"))
            for key in unit["keys"]:
                event_type = "letter" if kind in ("spell", "initial", "mixed") and key.isalpha() else "sign"
                events.append((unit["lookup"], key, event_type))
                total += 1
        if sum(kinds.values()) > MAX_EVENTS or total > MAX_EVENTS:
            raise CueError(c["position"], "LIMIT", "Select a shorter excerpt.")
        blocks.append((c["startMs"]/1000, c["endMs"]/1000, c["sourceText"], text))
        resolved.append(events)
    conflicts = {key: sorted(terms) for key, terms in initials.items() if len(terms) > 1}
    for c in cues:
        c["warnings"] = []
        for u in c["units"]:
            # Retain the existing mapping, but surface gloss changes that can alter the lesson.
            if u["kind"] == "alias" and u["lookup"] != u["keys"][0] and (
                    u["lookup"] == "woman" or u["keys"][0] == "not"
                    or u["lookup"].endswith("s") and not u["keys"][0].endswith("s")):
                c["warnings"].append("check-alias")
            if u["kind"] == "initial" and u["keys"][0] in conflicts:
                c["warnings"].append("ambiguous-initial")
        c["warnings"] = sorted(set(c["warnings"]))
        c["issues"] = sorted(set(c["issues"]))
        c["status"] = "review" if c["issues"] else ("draft" if manual else "captions-only")

    signs, report = S.plan(blocks, marks, resolved=resolved)
    if len(signs) != total:
        raise ValueError("Planner changed the resolved sign count.")
    origin = cues[0]["startMs"] if bounds else 0
    cursor = 0
    for c in cues:
        for unit in c["units"]:
            unit["events"] = []
            for key in unit["keys"]:
                sign = signs[cursor]
                if key != sign.key:
                    raise ValueError("Planner changed the sign order.")
                cursor += 1
                unit["events"].append(dict(key=runtime_key(key), atMs=round(sign.t0*1000)-origin,
                                           endMs=round(sign.t1*1000)-origin, rate=round(sign.rate, 6)))
    if manual and not total and not any(c["issues"] for c in cues):
        cues[0]["issues"].append("no-sign-events")
        cues[0]["status"] = "review"
    status = "captions-only" if not manual else ("blocked" if any(c["issues"] for c in cues) else "draft")
    lesson = dict(schema="signsaathi.lesson.v1", revision=revision, dataset=number, mode=mode,
                  glossOrigin="interpreter_manual" if manual else None, status=status,
                  offsetMs=origin, cues=cues, groups=dict(kinds), eventCount=total, initialConflicts=conflicts)
    return dict(lesson=lesson, signs=signs, report=report, blocks=blocks)


def require_complete(plan):
    lesson = plan["lesson"]
    if lesson["status"] != "draft" or not plan["signs"]:
        cue = next((c for c in lesson["cues"] if c["issues"]), None)
        if cue:
            raise CueError(cue["position"], "REVIEW", ", ".join(cue["issues"]))
        raise ValueError("This source has no signable interpreter gloss.")
    return plan
