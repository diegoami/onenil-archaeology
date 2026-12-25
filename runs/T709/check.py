#!/usr/bin/env python3
"""T709 (F701): the finding's cited instructions, its callers and its counts against the records, without the originals.

    python3 runs/T709/check.py --check
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import check_depth  # noqa: E402

CODE = ROOT / 'static/1-0-exe/code'
FINDING = ROOT / 'findings/F701.md'
GAMES = ('m06', 'm93', 'm176', 'm01', 'm02')
CITED = {'1AE2': 'C80A0000', '1AFA': '26807D0620', '1B2D': '80BDCED100', '1B32': '7506', '1B34': '8346FC20', '1BEC': '9A6D072A23', '1F3B': '57', '1F3C': '0E',
         '41A3': '0E', '41A8': '9A6D072A23', '41AE': '803E54CF00', '41B3': '7519', '41C3': 'E86DDD', '41F5': 'E8EAD8', '5D4D': 'E876CE', '2CA2': 'E821FF'}
# the return address of every near call of 1AE2
RETURNS = ('14FF', '150C', '1C00', '27CE', '2BDF', '2F4C', '37BC', '37D1', '37E5', '37FA', '41A7', '41F8', '4877', '4889', '48B1', '48C3', '497A', '49A5', '49F3', '55CE', '82DA', '8302')
RULE = {'37BC': lambda h: h['last_1F33_push'][1], '37D1': lambda h: h['previous_call']['s'], '37E5': lambda h: h['previous_call']['result'], '37FA': lambda h: h['previous_call']['s'],
        '1C00': lambda h: h['r_of_1BD6'], '150C': lambda h: h['previous_call']['s'], '14FF': lambda h: h['segments']['D7C2']}
IN_TABLE = ('37BC', '37D1', '37FA', '1C00', '150C', '14FF')
SKIPPED = ('m02', 164754, 4)          # the one entry of 41F8 that 1F33 did not write


def listing():
    """{offset: bytes} of segment 0AB9 of the committed listings."""
    out = {}
    for path in sorted(CODE.glob('seg_0AB9_*.asm')):
        for line in path.read_text().splitlines():
            m = re.match(r'([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*(.*)', line)
            if m:
                out[m[1]] = (m[2].replace(' ', ''), m[3])
    return out


def listing_problems(code=None, cited=CITED, returns=RETURNS):
    code = code or listing()
    out = [f'0AB9:{at}: the listing has {code.get(at, ("nothing",))[0]}, not {raw}' for at, raw in cited.items() if code.get(at, ('',))[0] != raw]
    called = {f'{int(at, 16) + len(raw) // 2:04X}' for at, (raw, text) in code.items() if re.fullmatch(r'call\s+0x1ae2', text)}
    if called != set(returns):
        out.append(f'the calls of 1AE2 return to {sorted(called)}')
    return out


def records():
    return {g: json.loads((HERE / f'newgame-{g}-r0001.json').read_text()) for g in GAMES}


def record_problems(docs):
    out, fifth_way = [], 0
    for game, doc in docs.items():
        for h in doc['hits']:
            ret, value, where = h['from'], h['value'], f'{game} draw {h["draw"]} at {h["from"]}'
            if h['cs'] != 0x12DC or h['ss'] != 0x403F:
                out.append(f'{where}: not the harness segments stated')
            if ret not in RETURNS:
                out.append(f'{where}: not a caller')
            elif ret in RULE and value != RULE[ret](h):
                out.append(f'{where}: the word {value:04X} is not the rule')
            elif ret == '41F8' and value != h['cs']:
                if (game, h['draw'], value) != SKIPPED or not value < h['previous_call']['result']:
                    out.append(f'{where}: the word {value:04X} is not CS')
            elif ret == '41A7':
                halves = [w for w in ('0AB9:7DCB', '0AB9:7E71') if w in h.get('chain', [])]
                if value not in (0x3E60, 0x3E5A) or (halves and value != {'0AB9:7DCB': 0x3E60, '0AB9:7E71': 0x3E5A}[halves[0]]):
                    out.append(f'{where}: the word {value:04X} is not the saved BP stated')
            elif ret == '2BDF' and '0AB9:5D50' in h.get('chain', []):
                fifth_way += 1
                if value != h['slot'] + 34:
                    out.append(f'{where}: the word is not the slot + 34')
    if fifth_way != 4:
        out.append(f'2BDF by 5D4D: {fifth_way} entries, not 4')
    return out


def shipped_problems():
    out = []
    hits = json.loads((HERE / 'shipped-hits-r0001.json').read_text())['hits']
    writers = json.loads((HERE / 'shipped-writers-r0001.json').read_text())['hits']
    for ret, total in (('37BC', 541), ('37D1', 541), ('37E5', 239), ('37FA', 239), ('1C00', 22), ('150C', 185)):
        same = [h['value'] == RULE[ret](h) for h in hits if h['from'] == ret]
        if (sum(same), len(same)) != (total, total):
            out.append(f'forced {ret}: {sum(same)}/{len(same)}, not {total}/{total}')
    for ret, at in (('1C00', '24BC:0D12'), ('150C', '0AB9:1B63'), ('14FF', '0AB9:8998'), ('41A7', '0AB9:0F94'), ('41F8', '0AB9:1F3C'), ('27CE', '0AB9:1CCC')):
        seen = {h['last_writer'][0] for h in writers if h['from'] == ret}
        if seen != {at}:
            out.append(f'forced {ret}: written at {seen}, not {at}')
    return out


def writer_problems(doc=None, hits=None):
    """The runs of way A's writer (m93's entry 287, m176's 380): the last write of the slot is the mouse poll's saved BP."""
    out = []
    for game, entry, stored in (('m93', 287, 'writers-m93-e0287-r0001.json'), ('m176', 380, 'writers-m176-e0380-r0001.json')):
        one = doc if doc and doc['image'] == game else json.loads((HERE / stored).read_text())
        hit = (hits or records()[game]['hits'])[one['entry'] - 1]
        last = one['last_writes'][-1]
        want = (entry, hit['draw'], hit['value'], hit['slot'], '24BC:0259', hit['value'], ['24BC:0C65', '1998:00F1', '0AB9:7A00', '0AB9:7B4E'])
        got = (one['entry'], one['draw'], one['value'], one['slot'], last['at'], int(last['data'], 16), last['chain'][:4])
        if got != want or not last['bp'] == one['value'] == one['slot'] + 34:
            out.append(f'the writer of {game} entry {entry} is not as stated: {got}')
    return out


def delay0_problems(doc=None, old=None):
    """m93 at watched speed 0: the same entry reads the older word, with its two writers; the entries before are the delayed week's."""
    doc = doc or json.loads((HERE / 'delay0-m93-r0001.json').read_text())
    old = old or records()['m93']['hits']
    low, high = doc['writer_low'], doc['writer_high']
    out = []
    got = (doc['declared_change']['from'], doc['declared_change']['to'], doc['speed_writes'], doc['speed_at_end'], doc['entry'], doc['draw'], doc['slot'], doc['value'])
    if got != (7, 0, [], 0, 287, 15349, 0x3E4E, 0x010B):
        out.append(f'delay 0: {got}')
    for byte, write, at in ((0x0B, low, '0AB9:3908'), (0x01, high, '0AB9:01A6')):
        offset = 0 if at.endswith('3908') else 1
        stored = bytes.fromhex(write['data'])[::-1] if write['size'] == 2 else bytes.fromhex(write['data'])
        if write['at'] != at or stored[offset - write['offset_from_slot']] != byte:
            out.append(f'delay 0: the byte {byte:02X} was not written at {at}')
    key = lambda h: (h['draw'], h['from'], h['value'])
    if [key(h) for h in doc['hits'][:286]] != [key(h) for h in old[:286]] or len(doc['hits']) != 287:
        out.append('delay 0: entries 1 to 286 are not those of the delayed week')
    return out


def counts(docs, ret):
    """The text of a row's runs: `m06 367/367, ...`; a game without the return is left out."""
    parts = []
    for game, doc in docs.items():
        same = [h['value'] == RULE[ret](h) for h in doc['hits'] if h['from'] == ret]
        if same:
            parts.append(f'{game} {sum(same)}/{len(same)}')
    return ', '.join(parts)


def finding_problems(text, docs):
    out = [f'the finding has no row for {r}' for r in RETURNS if not re.search(rf'^\| `{r}` \|', text, re.M)]
    for ret in IN_TABLE:
        row = next((line for line in text.splitlines() if line.startswith(f'| `{ret}` |')), '')
        if counts(docs, ret) not in row:
            out.append(f'the row of {ret} does not hold the records\' counts: {counts(docs, ret)}')
    return out


def problems():
    docs = records()
    return listing_problems() + record_problems(docs) + shipped_problems() + finding_problems(FINDING.read_text(), docs) + writer_problems() + delay0_problems() + check_depth.problems()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    found = problems()
    for line in found[:20]:
        print(line)
    print('T709 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
