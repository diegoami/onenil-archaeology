#!/usr/bin/env python3
"""T166: continue T163's declared-XI repairs to their T160 targets.

    .cache/venv/bin/python runs/T166/target.py --run [--commit] [--only NAME]
    .cache/venv/bin/python runs/T166/target.py --check

Only the suffix after T163's authenticated stopped-week image is run. The public record binds that
prefix by canonical digest; private images never enter git. --check needs no originals except for
its explicit week-55 -> 56 original replay.
"""
import argparse
import copy
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import team_selection as ts  # noqa: E402


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


t163 = module("t163repair", "runs/T163/repair.py")
chain = t163.chain
RECORD = HERE / "targets-r0001.jsonl"
IMAGES = ROOT / ".cache/oracle/T166"
SCHEMA = "declared-xi-target/1"
# Declining repeated substitution opportunities can exceed T160's 600 waits (week 52 did).
# This is only match.Week's loop bound; original behavior and team policy are unchanged.
KEY_WAITS = 5000


def encoded(row):
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def prefixes():
    return {(r["from"], r["to"]): r for r in t163.recorded()}


def prefix_images(row):
    """Read and authenticate every T163 image, retaining the full earlier-state chain for T159."""
    import oracle
    directory = ROOT / ".cache/oracle/T163" / row["from_sha256"][:16]
    images = []
    for number, week in enumerate(row["weeks"], 1):
        path = next(directory.glob(f"week-{number:02d}-*.1-0"))
        raw = path.read_bytes()
        if ts.sha(raw) != week["image_sha256"] or raw[oracle.WEEK] != week["week"]:
            raise SystemExit(f"T166 FAILED: {path} is not its recorded T163 image")
        images.append(raw)
    if not images or ts.sha(images[-1]) != row["final_sha256"]:
        raise SystemExit("T166 FAILED: the T163 stopped-week image is absent or inconsistent")
    return images


def difference(image, target):
    import save
    out = []
    for (block, size), offset in zip(save.BLOCKS, chain.offsets()):
        count = sum(a != b for a, b in zip(image[offset:offset + size], target[offset:offset + size]))
        if count:
            out.append({"block": block, "bytes_differing": count, "size": size})
    return out


def run_pair(old, prefix, saves):
    import oracle
    oracle.MAX_KEY_WAITS = KEY_WAITS
    pair = (old["from"], old["to"])
    if ts.sha(saves[old["from"]]) != old["from_sha256"] or ts.sha(saves[old["to"]]) != old["to_sha256"]:
        raise SystemExit(f"T166 FAILED: {pair}: a T160 source/target digest differs")
    prior = prefix_images(prefix)
    raw = prior[-1]
    target = saves[old["to"]]
    start_week, target_week = raw[oracle.WEEK], target[oracle.WEEK]
    if start_week != old["stopped"]["week"] or target_week < start_week:
        raise SystemExit(f"T166 FAILED: {pair}: invalid stopped/target weeks {start_week}/{target_week}")
    weeks = []
    if target_week > start_week:
        o = oracle.Oracle(raw, team_policy=ts.POLICY_V2)
        earlier = [chain.state(saves[old["from"]])]
        earlier[0].key = old["from"]
        for number, image in enumerate(prior, 1):
            state = chain.state(image)
            state.key = f"T163 {old['from']} image {number}"
            earlier.append(state)
        outdir = IMAGES / old["from_sha256"][:16]
        outdir.mkdir(parents=True, exist_ok=True)
        for _ in range(chain.MAX_WEEKS):
            started = time.monotonic()
            image, info = o.week()
            info["seconds"] = round(time.monotonic() - started)
            info["rules"], state = chain.rules(image, earlier)
            if info["rules"]["errors"]:
                raise SystemExit(f"T166 FAILED: {pair}: rule errors {info['rules']['errors']}")
            earlier.append(state)
            sequence = len(prior) + len(weeks) + 1
            (outdir / f"week-{sequence:02d}-{image[oracle.WEEK]:02d}.1-0").write_bytes(image)
            weeks.append(info)
            print(f"  {pair[0]} -> {pair[1]}: week {image[oracle.WEEK]} with "
                  f"{len(info['team_selections'])} selections in {info['seconds']} s", flush=True)
            if image[oracle.WEEK] == target_week:
                raw = image
                break
        else:
            raise SystemExit(f"T166 FAILED: {pair}: target week {target_week} not reached")
    diff = difference(raw, target)
    return {
        "schema": SCHEMA, "rule": ts.POLICY_V2,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "from": old["from"], "from_sha256": old["from_sha256"],
        "to": old["to"], "to_sha256": old["to_sha256"], "stopped": old["stopped"],
        "t163_record_sha256": ts.sha(encoded(prefix)),
        "start_week": start_week, "target_week": target_week, "start_sha256": prefix["final_sha256"],
        "weeks": weeks, "final_sha256": oracle.sha(raw),
        "verdict": "identical" if raw == target else "differs", "differing_blocks": diff,
    }


def verify(old, prefix, record, target_week=None):
    prefix_text = f"T166 FAILED: {record.get('from')}: "
    if record["schema"] != SCHEMA or record["rule"] not in (ts.POLICY, ts.POLICY_V2):
        raise SystemExit(prefix_text + "schema/rule differs")
    for key in ("from", "from_sha256", "to", "to_sha256", "stopped"):
        if record[key] != old[key]:
            raise SystemExit(prefix_text + f"{key} differs from T160")
    if record["t163_record_sha256"] != ts.sha(encoded(prefix)) or \
            record["start_sha256"] != prefix["final_sha256"] or \
            record["start_week"] != old["stopped"]["week"]:
        raise SystemExit(prefix_text + "the T163 prefix binding differs")
    if target_week is not None and record["target_week"] != target_week:
        raise SystemExit(prefix_text + "the target week differs from the T160 target")
    if record["target_week"] < record["start_week"]:
        raise SystemExit(prefix_text + "the target precedes the stopped week")
    expected_weeks = list(range(record["start_week"] + 1, record["target_week"] + 1))
    if [week["week"] for week in record["weeks"]] != expected_weeks:
        raise SystemExit(prefix_text + "the suffix weeks are not the stopped-to-target sequence")
    for week in record["weeks"]:
        if week["rules"]["errors"]:
            raise SystemExit(prefix_text + f"week {week['week']} has rule errors")
    final = record["weeks"][-1]["image_sha256"] if record["weeks"] else record["start_sha256"]
    if record["final_sha256"] != final:
        raise SystemExit(prefix_text + "the final image is not the suffix's last state")
    if (record["verdict"] == "identical") != (record["final_sha256"] == record["to_sha256"]) or \
            record["verdict"] not in ("identical", "differs") or \
            (record["verdict"] == "identical") == bool(record["differing_blocks"]):
        raise SystemExit(prefix_text + "verdict/digests/differing blocks disagree")
    if any(selection for week in record["weeks"] for selection in week["team_selections"]):
        # Reuse T163's public selection validator by presenting the suffix as its own repair row.
        suffix_old = copy.deepcopy(old)
        suffix_old["stopped"] = {"week": record["target_week"]}
        t163.verify(suffix_old, {
            "schema": "declared-xi-repair/1", "rule": record["rule"],
            "from": record["from"], "from_sha256": record["from_sha256"],
            "to": record["to"], "to_sha256": record["to_sha256"], "stopped": suffix_old["stopped"],
            "weeks": record["weeks"], "final_sha256": record["final_sha256"],
            "verdict": "played-past-stop",
        })


def check(saves):
    old, lines, prior = t163.expected(), recorded(), prefixes()
    want = {(r["from"], r["to"]) for r in old}
    got = {(r["from"], r["to"]) for r in lines}
    if got != want or len(lines) != len(want):
        raise SystemExit(f"T166 FAILED: record holds {len(got)} pairs, expected {len(want)}")
    by_pair = {(r["from"], r["to"]): r for r in lines}
    for source in old:
        pair = (source["from"], source["to"])
        verify(source, prior[pair], by_pair[pair],
               saves[source["to"]][144042] if saves else None)
    print(f"T166 record ok: {len(lines)} repaired stops continued to their targets")
    if not saves:
        print("T166 skipped original replay: no 96 saves under .cache")
        return
    with chain.locked():
        source = next(r for r in old if r["stopped"]["week"] == 55 and
                      r["to"] == "saves/post-league30/SAVE1.1-0")
        again = run_pair(source, prior[(source["from"], source["to"])], saves)
    recorded_row = by_pair[(source["from"], source["to"])]
    if again["final_sha256"] != recorded_row["final_sha256"] or again["verdict"] != recorded_row["verdict"]:
        raise SystemExit("T166 FAILED: the independent week-55 -> 56 suffix differs")
    print("T166 original check ok: week 55 -> 56 repeated byte for byte")


def commit():
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    count = len(recorded())
    subprocess.run(["git", "commit", "-q", "-m", f"T166: {count} repaired stops continued (append-only)"],
                   cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--only")
    args = parser.parse_args()
    saves = chain.corpus()
    if args.run:
        if not saves:
            raise SystemExit("T166: --run needs the private 96 corpus")
        prior = prefixes()
        done = {(r["from"], r["to"]) for r in recorded()}
        for old in t163.expected():
            pair = (old["from"], old["to"])
            if pair in done or (args.only and args.only not in old["from"] and args.only not in old["to"]):
                continue
            with chain.locked():
                record = run_pair(old, prior[pair], saves)
            with RECORD.open("a") as output:
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"{pair[0]} -> {pair[1]}: {record['verdict']} at week {record['target_week']}", flush=True)
            if args.commit:
                commit()
    if args.check:
        check(saves)


if __name__ == "__main__":
    main()
