"""T427: the weeks of the career as the census sees them: the class of the week (`DS:A26A[week]`), the matches the week lists (`1B55:421A`), the draws, and the draws of the three places the finding reads
(the squad pass over the clubs without a match, `0AB9:ED5B`; the shuffle, `1B55:6E0E` and `6E22`; the pick, `1B55:6D92`; these are the return addresses in the draw's call chain).

Private input: the per-draw captures `.cache/oracle/T431/week-NN.json.gz` and the week images `.cache/oracle/T431/images/week-NN-WW.1-0` of the T431 run; the start is the shipped save. The output holds counts only (rule 14)."""
import gzip
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools/data'))
import save  # noqa: E402

spec = importlib.util.spec_from_file_location('t427_t256_weeks', ROOT / 'runs/T256/oracle.py')
T256 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = T256
spec.loader.exec_module(T256)

CAPTURES = ROOT / '.cache/oracle/T431'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
SHUFFLE, PICK, REST = ('1B55:6E0E', '1B55:6E22'), '1B55:6D92', '0AB9:ED5B'
EVENTS = ('0AB9:97F0', '0AB9:9800', '0AB9:980E')       # the returns of the calls inside 0AB9:97E6 and 9804, the helpers of 9840 (the events pass of the clubs without a match); a chain holds the nearest frames only


def classes():
    """`DS:A26A[0..63]` from the data segment's hex."""
    return list(T256.data_bytes(0xA26A, 0xA26A + 64))


def listed(img, week):
    """`1B55:421A(week)`: the clubs in the order of `DS:D7D6` whose calendar entry of the week has an opponent and a venue nibble, each not already listed (nor as the opponent of a listed club)."""
    order = img[OFF['DS:D7D6']:OFF['DS:D7D6'] + 176]
    base = OFF['[DS:D7CA]']
    seen, count = set(), 0
    for club in order:
        at = base + 174 * (club - 1) + 3 * (week - 1)
        opp, status = img[at + 1], img[at + 2]
        if opp == 0 or status & 15 == 0 or club in seen:
            continue
        seen.update((club, opp))
        count += 1
    return count


def week_rows(weeks, captures=CAPTURES, start=None):
    cls = classes()
    prev = SAVE.read_bytes() if start is None else start
    first = next(iter(weeks))
    if first > 1:
        prev = sorted((captures / 'images').glob(f'week-{first - 1:02d}-*.1-0'))[0].read_bytes()
    rows = {}
    for w in weeks:
        doc = json.loads(gzip.open(captures / f'week-{w:02d}.json.gz', 'rt').read())
        counts = {'rest': 0, 'events': 0, 'shuffle': 0, 'pick': 0}
        for ci, n in doc['draw_chain_n']:
            chain = doc['chains'][ci]
            counts['rest'] += REST in chain
            counts['events'] += any(f in chain for f in EVENTS)
            counts['shuffle'] += any(f in chain for f in SHUFFLE)
            counts['pick'] += PICK in chain
        rows[str(w)] = {'class': cls[w], 'listed': listed(prev, w), 'draws': doc['draws'], **counts}
        images = sorted((captures / 'images').glob(f'week-{w:02d}-*.1-0'))
        prev = images[0].read_bytes()
    return rows
