#!/usr/bin/env python3
"""The week's call graph: static/1-0-exe/week-graph.tsv, byte for byte (T157).

    python3 tools/static/weekgraph.py            write the table and week.md's counts
    python3 tools/static/weekgraph.py --check    regenerate in memory and compare (the table and
                                                 week.md's counts); every direct
                                                 callee of the week advance anchored; the season
                                                 schedule against the T54 session; mutation-proven

Reads only committed files: static/1-0-exe/calls.tsv, index.tsv, drawsites.tsv,
static/areas.tsv, the findings and static docs (for citations), the data dump of DS (the
schedule at DS:A26A) and runs/T54 (the witnessed matches).

Every routine reachable from the weekly loop 0006:1B52 through direct calls gets a row: its
depth (breadth-first, callees visited in address order), its first caller, its area and the
index's basis, the RNG draw sites inside it, and a status:
  anchored   a `routine` row of static/areas.tsv names it (or its segment is a runtime/library row)
  cited      its address appears in findings/*.md or static/1-0-exe/*.md (week.md excluded)
  uncited    neither
"""
import glob
import json
import os
import re
import sys
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATIC = os.path.join(ROOT, "static")
EXE = os.path.join(STATIC, "1-0-exe")
OUT = os.path.join(EXE, "week-graph.tsv")
PAGE = os.path.join(EXE, "week.md")
# week.md's counts are written between these markers, so the page cannot go stale (#341)
BEGIN, END = "<!-- weekgraph:counts -->", "<!-- /weekgraph:counts -->"
# the page's table groups the areas thus, in this order
GROUPS = (("match (both engines, from the matchday)", ("match",)), ("unknown", ("unknown",)),
          ("season", ("season",)), ("competitions", ("competitions",)), ("finance", ("finance",)),
          ("transfers", ("transfers",)), ("squad", ("squad",)), ("career", ("career",)),
          ("staff, tactics, save-load, program", ("staff", "tactics", "save-load", "program")))
STATUSES = ("anchored", "cited", "uncited")
ROOTS = ("0006:1B52",)
ADVANCE = "01EF:4D08"
SCHEDULE = 0xA26A          # DS offset of the byte per week (01EF:4D2D, 01EF:4ACD)
WEEKS = 59                 # weeks 0..58: 58 is the season end (01EF:4E78)
T54 = os.path.join(ROOT, "runs/T54/session-r0001")
# the T54 session's played matches in order (their full-time steps), each classified by the
# game's own header text, not by the capture's step labels
T54_MATCHES = (12, 19, 26, 33, 41, 60, 88, 107, 116)
HEADER_KIND = (("LEAGUE MATCH #", 0), ("FRIENDLY #", 1), ("LEAGUE CUP R#", 3))


def rows(path):
    with open(path) as f:
        lines = [ln.rstrip("\n") for ln in f if ln.strip() and not ln.startswith(";")]
    head = lines[0].split("\t")
    return [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]


def load():
    calls = {}
    for r in rows(os.path.join(EXE, "calls.tsv")):
        calls.setdefault(r["caller"], set()).add(r["callee"])
    index = {r["routine"]: (r["area"], r["basis"]) for r in rows(os.path.join(EXE, "index.tsv"))}
    draws = {}
    for r in rows(os.path.join(EXE, "drawsites.tsv")):
        draws[r["routine"]] = draws.get(r["routine"], 0) + 1
    anchors, segments = set(), set()
    for r in rows(os.path.join(STATIC, "areas.tsv")):
        if r["scope"] == "segment":
            segments.add(r["address"])
        else:
            anchors.add(r["address"])
    docs = sorted(glob.glob(os.path.join(ROOT, "findings", "*.md")) +
                  [p for p in glob.glob(os.path.join(EXE, "*.md")) if not p.endswith("week.md")])
    text = "\n".join(open(p).read() for p in docs).upper()
    return calls, index, draws, anchors, segments, text


def status(r, anchors, segments, text):
    if r in anchors or r.split(":")[0] in segments:
        return "anchored"
    return "cited" if r.upper() in text else "uncited"


def graph(calls, index, draws, anchors, segments, text):
    depth, first = {}, {}
    q = deque()
    for r in ROOTS:
        depth[r], first[r] = 0, "-"
        q.append(r)
    while q:
        x = q.popleft()
        for y in sorted(calls.get(x, ())):
            if y not in depth:
                depth[y], first[y] = depth[x] + 1, x
                q.append(y)
    out = []
    for r in sorted(depth, key=lambda a: (depth[a], a)):
        area, basis = index.get(r, ("unknown", "unknown"))
        out.append((r, depth[r], first[r], area, basis, draws.get(r, 0),
                    status(r, anchors, segments, text)))
    return out


def render(g):
    counts = {}
    for row in g:
        if row[3] not in ("runtime", "library"):
            counts[row[6]] = counts.get(row[6], 0) + 1
    lines = ["; the week's call graph (tools/static/weekgraph.py; method in its docstring): every routine "
             "reachable from the weekly loop 0006:1B52",
             "; game routines (not runtime/library): " +
             ", ".join("%s %d" % (k, counts[k]) for k in ("anchored", "cited", "uncited") if k in counts),
             "routine\tdepth\tfirst_caller\tarea\tbasis\tdraw_sites\tstatus"]
    lines += ["%s\t%d\t%s\t%s\t%s\t%d\t%s" % row for row in g]
    return "\n".join(lines) + "\n"


def counts_section(g):
    """week.md's counts: the game routines (not runtime/library) by status, and by area group."""
    game = [row for row in g if row[3] not in ("runtime", "library")]
    total = {k: sum(1 for row in game if row[6] == k) for k in STATUSES}
    seen = {row[3] for row in game} - {a for _, areas in GROUPS for a in areas}
    if seen:
        raise SystemExit("weekgraph: areas outside the page's groups: %s" % sorted(seen))
    lines = [BEGIN,
             "[derived: week-graph.tsv, written by `tools/static/weekgraph.py`] Of the %d game routines "
             "(not runtime or library) the week reaches, %d are anchored, %d are cited (the routine's "
             "address, segment included, appears in a finding or static doc) and %d are uncited. By "
             "area (a group lists only its areas the week reaches):" % (len(game), total["anchored"], total["cited"],
                                                           total["uncited"]),
             "",
             "| Area | Anchored | Cited | Uncited |",
             "| --- | --- | --- | --- |"]
    for label, areas in GROUPS:
        if len(areas) > 1:
            label = ", ".join(a for a in areas if any(row[3] == a for row in game))
        n = [sum(1 for row in game if row[3] in areas and row[6] == k) for k in STATUSES]
        lines.append("| %s | %d | %d | %d |" % (label, *n))
    lines.append(END)
    return "\n".join(lines)


def page_with(text, section):
    a, b = text.find(BEGIN), text.find(END)
    if a < 0 or b < a:
        raise SystemExit("weekgraph: week.md has no %s ... %s section" % (BEGIN, END))
    return text[:a] + section + text[b + len(END):]


def schedule():
    """The byte per week at DS:A26A, from the committed data dump of DS."""
    data = {}
    for p in sorted(glob.glob(os.path.join(EXE, "data", "ds_2864_*.hex"))):
        for ln in open(p):
            m = re.match(r"([0-9A-F]{4})  ((?:[0-9A-F]{2} ){31}[0-9A-F]{2})", ln)
            if m:
                base = int(m.group(1), 16)
                for i, b in enumerate(m.group(2).split()):
                    data[base + i] = int(b, 16)
    return [data[SCHEDULE + w] for w in range(WEEKS)]


def witnessed_kinds():
    kinds = []
    for n in T54_MATCHES:
        with open(os.path.join(T54, "step-%04d.json" % n)) as f:
            text = json.load(f)["text"]
        hit = [k for h, k in HEADER_KIND if h in text]
        if len(hit) != 1:
            raise SystemExit("weekgraph: step-%04d has no single match header" % n)
        kinds.append(hit[0])
    return kinds


def check():
    calls, index, draws, anchors, segments, text = load()
    errors = []
    with open(OUT) as f:
        if f.read() != render(graph(calls, index, draws, anchors, segments, text)):
            errors.append("week-graph.tsv is not what the generator writes")
    with open(PAGE) as f:
        page = f.read()
    if page_with(page, counts_section(graph(calls, index, draws, anchors, segments, text))) != page:
        errors.append("week.md's counts are not what the generator writes")
    for c in sorted(calls.get(ADVANCE, ())):
        if status(c, anchors, segments, "") != "anchored":
            errors.append("%s, a direct callee of the week advance, has no anchor" % c)
    sched, seen = schedule(), witnessed_kinds()
    if sched[1:1 + len(seen)] != seen:
        errors.append("the schedule's weeks 1-%d %s differ from T54's matches %s"
                      % (len(seen), sched[1:1 + len(seen)], seen))
    # mutation: one edge of the week advance dropped must change the table
    victim = sorted(calls[ADVANCE])[0]
    mutated = {k: (v - {victim} if k == ADVANCE else v) for k, v in calls.items()}
    if render(graph(mutated, index, draws, anchors, segments, text)) == render(
            graph(calls, index, draws, anchors, segments, text)):
        errors.append("mutation not refused: dropping %s -> %s left the table unchanged" % (ADVANCE, victim))
    if errors:
        raise SystemExit("weekgraph FAILED:\n  " + "\n  ".join(errors))
    print("weekgraph ok: %d routines; the week advance's %d callees anchored; schedule weeks 1-%d "
          "match T54; an edge drop is refused" % (len(graph(calls, index, draws, anchors, segments, text)),
                                                  len(calls[ADVANCE]), len(seen)))


def main():
    if "--check" in sys.argv[1:]:
        check()
        return 0
    calls, index, draws, anchors, segments, text = load()
    g = graph(calls, index, draws, anchors, segments, text)
    with open(OUT, "w", newline="\n") as f:
        f.write(render(g))
    with open(PAGE) as f:
        page = f.read()
    with open(PAGE, "w", newline="\n") as f:
        f.write(page_with(page, counts_section(g)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
