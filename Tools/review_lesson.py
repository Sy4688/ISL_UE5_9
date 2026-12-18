"""Write private, offline cue reviews to Saved/LessonReview. Default is Video7, cues 55–73."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from html import escape
from pathlib import Path

import signsaathi_doctor as doctor
import isl_lesson as lesson
import signsaathi_paths

OUTPUT = doctor.ROOT / "Saved/LessonReview"


def inventory(snapshot):
    raw = (doctor.ROOT / "Content/SignData/sign_index.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    index, report = json.loads(raw), doctor.Report()
    editor = doctor.read_editor(report, snapshot, digest)
    if snapshot and not editor:
        raise ValueError("Refresh the editor snapshot before planning.")
    files = {p.relative_to(doctor.ROOT).as_posix(): doctor.file_state(p)
             for p in (doctor.ROOT / "Content/Signs").rglob("*.uasset")}
    usable, excluded = doctor.catalog(report, index, files, editor)
    if report.result("player")["exit_code"]:
        raise ValueError("Resolve player errors in signsaathi_doctor before review.")
    marks = {key: m for key, m in usable.items() if key not in excluded}
    targets = {lesson.runtime_key(k): index[k]["clips"][index[k]["use"]]["path"] for k in marks}
    return marks, targets, digest


def clock(ms):
    minutes, ms = divmod(ms, 60000)
    return f"{minutes:02}:{ms/1000:06.3f}"


def metrics(data):
    cues = data["cues"]
    costs = Counter()
    tail = 0
    for cue in cues:
        for unit in cue["units"]:
            for event in unit["events"]:
                tail = max(tail, event["endMs"])
                if unit["kind"] in ("spell", "initial", "mixed"):
                    costs[unit["lookup"]] += event["endMs"] - event["atMs"]
    return dict(cues=len(cues), events=data["eventCount"],
                flags=sum(bool(c["issues"] or c["warnings"]) for c in cues),
                seconds=round(sum(costs.values())/1000, 2),
                tail=max(0, tail + data["offsetMs"] - cues[-1]["endMs"])/1000,
                spellingMs=dict(costs.most_common()))


def card(cue):
    tokens = []
    for u in cue["units"]:
        kind = u["kind"]
        tag = " · ".join(u["keys"]) or u["reason"]
        label = u["text"] if kind == "direct" else u["text"] + " → " + tag
        hint = f'{kind} · {u["start"]}–{u["end"]} {u["reason"]}'
        if u["events"]:
            hint += " · " + clock(u["events"][0]["atMs"]) + f' · {u["events"][0]["rate"]:.2f}×'
        tokens.append(f'<span class="token {kind}" title="{escape(hint)}">{escape(label)}</span>')
    flags = [*cue["issues"], *cue["warnings"]]
    return f"""<article id="cue-{cue['position']}" data-flag="{int(bool(flags))}">
    <div><strong>#{cue['position']}</strong><small>{clock(cue['startMs'])} – {clock(cue['endMs'])}</small>
    <b>{escape(' · '.join(flags))}</b></div>
    <div class="copy"><small>English</small>{escape(cue['sourceText']) or '—'}</div>
    <div class="copy"><small>Manual gloss</small>{escape(cue['glossText']) or '—'}</div>
    <div><small>Planned signs</small>{''.join(tokens) or '—'}</div></article>"""


def page(title, body):
    template = Path(__file__).with_name("lesson_review.html").read_text(encoding="utf-8")
    return template.replace("{{TITLE}}", escape(title)).replace("{{CONTENT}}", body)


def detail(title, data):
    m = metrics(data)
    checked = "Editor snapshot" if data["editorChecked"] else "Files only · bindings unverified"
    abbreviated = {u["keys"][0] for c in data["cues"] for u in c["units"] if u["kind"] == "initial"}
    conflicts = "".join(f"<li>{escape(k.upper())} · {escape(', '.join(words))}</li>"
                        for k, words in data["initialConflicts"].items()
                        if k in abbreviated)
    totals = " · ".join(f"{count} {escape(kind)}" for kind, count in data["groups"].items())
    summary = f"""<p>{escape(data['status'].upper())} · {checked} · {m['cues']} cues · {m['events']} events
    · {m['seconds']:.2f} s spelling · {m['tail']:.3f} s sign overrun</p>
    <small>{totals} · {m['flags']} flagged cues</small>
    <div class="legend"><span class="token direct">Direct</span> <span class="token alias">Alias</span>
    <span class="token spell">Spelling / digits</span> <span class="token initial">Initial / exemption</span>
    <span class="token unresolved">Unresolved</span></div>"""
    if conflicts:
        summary += f"<details><summary>Terms sharing an initial</summary><ul>{conflicts}</ul></details>"
    return page(title, summary + "".join(card(c) for c in data["cues"]))


def write(stem, data, html):
    # All exports are disposable drafts. Never touch the dataset or the published lesson.
    for extension, content in ((".json", json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False)),
                               (".html", html)):
        target = OUTPUT / (stem + extension)
        temp = target.with_suffix(extension + ".tmp")
        temp.write_text(content, encoding="utf-8")
        temp.replace(target)


def review(args, number, bounds, catalog):
    marks, targets, digest = catalog
    stem = f"Video{number+1}" if number else "Custom"
    if bounds:
        stem += "-%d-%d" % tuple(bounds)
    title = (f"Lesson {number:02} · Video{number+1}" if number else "Custom subtitles")
    if bounds:
        title += " · Cues %d–%d" % tuple(bounds)
    topic = ""
    try:
        path, media = doctor.lesson_files(args.dataset, number) if number else (args.file, None)
        topic = path.stem.partition(" - ")[2].partition("Basic English Grammar")[0].strip(" _") if number else ""
        data = lesson.prepare(path, marks, args.mode or "bilingual", number,
                              bounds, args.protect, args.gloss_file)["lesson"]
        used = {e["key"] for c in data["cues"] for u in c["units"] for e in u["events"]}
        data.update(indexSha256=digest, targets={k: targets[k] for k in sorted(used)},
                    editorChecked=bool(args.editor), media=media.name if media else None)
        summary = dict(title=title, stem=stem, status=data["status"], **metrics(data))
        html = detail(title + (" · " + topic if topic else ""), data)
    except (ValueError, OSError) as error:
        reason = str(error) or "Check the link, subtitle and matching local video."
        summary = dict(title=title, stem=stem, status="blocked", error=reason)
        data = dict(schema="signsaathi.lesson.v1", status="blocked", error=reason)
        html = page(title, f'<article data-flag="1"><div><b>Blocked</b></div><div>{escape(reason)}</div></article>')
    summary["topic"] = topic
    write(stem, data, html)
    print(f"{stem:18} {data['status']:14} {summary.get('events', 0):5} events")
    return summary


def library(rows):
    totals = Counter()
    cards = []
    for row in rows:
        totals.update(row.get("spellingMs", {}))
        issue = row["status"] == "blocked"
        notes = escape(row["error"]) if "error" in row else (
            f'{row["cues"]} cues · {row["events"]} events · {row["flags"]} flagged cues')
        cost = "" if "error" in row else f'{row["seconds"]:.1f} s spelling'
        cards.append(f"""<article data-flag="{int(issue or bool(row.get('flags')))}">
            <div><a href="{row['stem']}.html">{row['title']}</a><small>{escape(row['topic'])}</small></div>
            <strong>{row['status'].upper()}</strong><div>{notes}</div><div>{cost}</div></article>""")
    burden = " · ".join(f"{escape(k)} {v/1000:.1f}s" for k, v in totals.most_common(8))
    blocked = sum(r["status"] == "blocked" for r in rows)
    body = f"""<p>{len(rows)-blocked} drafts · {blocked} blocked · {len(rows)} lessons</p>
    <details open><summary>Most time spent spelling across parsed lessons</summary>{burden}</details>"""
    write("index", rows, page("Lesson library", body + "".join(cards)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--lesson", type=int, choices=range(1, 25))
    source.add_argument("--all-lessons", action="store_true")
    source.add_argument("--file", type=Path)
    parser.add_argument("--dataset", type=Path, default=Path(signsaathi_paths.DATASET))
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--mode", choices=lesson.MODES)
    parser.add_argument("--gloss-file", type=Path)
    parser.add_argument("--cues", type=int, nargs=2, metavar=("FIRST", "LAST"))
    parser.add_argument("--protect", action="append", default=[])
    args = parser.parse_args()
    if bool(args.file) != bool(args.mode) or (args.gloss_file and args.mode not in ("english", "vtt")):
        parser.error("Use --file with --mode. Only english/vtt allow --gloss-file.")
    if args.all_lessons and args.cues:
        parser.error("Choose one lesson with --cues.")
    if any(p and p.resolve().is_relative_to(OUTPUT.resolve()) for p in [args.file, args.gloss_file]):
        parser.error("Keep source files outside the generated review folder.")
    try:
        catalog = inventory(args.editor)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if args.all_lessons:
        rows = [review(args, n, None, catalog) for n in range(1, 25)]
        library(rows)
        print(OUTPUT / "index.html")
    else:
        bounds = args.cues or (None if args.lesson or args.file else (55, 73))
        rows = [review(args, None if args.file else (args.lesson or 6), bounds, catalog)]
        print(OUTPUT / (rows[0]["stem"] + ".html"))
    return int(any(row["status"] == "blocked" for row in rows))


if __name__ == "__main__":
    sys.exit(main())
