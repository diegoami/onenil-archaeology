#!/usr/bin/env python3
"""T692: the season's end with `y`. T619's call 2 (week 57 to 0, the image at its start: career a's step 21) played once more, answering `y` to `Do you want to save the
full seasonal information?` (`01EF:4E7E`). Writes `runs/T692/season-end-yes-r0001.json` once; the seasonal file stays private (it holds names)."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import run as careers  # noqa: E402
import guest  # noqa: E402
import oracle  # noqa: E402
import save  # noqa: E402
import configuration as cfg  # noqa: E402


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def main():
    step = json.loads((HERE / 'a/step-021.json').read_text())
    with_n = json.loads((HERE / 'a/step-022.json').read_text())
    raw = careers.fetch('oracle/T692/a/step-021.1-0', careers.OUT / 'a/step-021.1-0', step['image_sha256'])
    o = oracle.Oracle(raw, team_policy=careers.POLICY)
    g = o.w.g
    cfg.set_watch(o, 0)
    seen = {'question_at_draw': None, 'save_at_draw': None, 'dismissal_at_draw': None}
    base = o.w.draws
    files_before = {n: sha(b) for n, b in g.files.items()}

    def wait(g):
        if seen['question_at_draw'] is None and not g.scancodes and g.image_address(g.stack_word(2), g.stack_word(0)) == guest.READKEY_LOOP \
                and 'seasonal information' in g.screen().text():
            seen['question_at_draw'] = o.w.draws - base
            g.press('y')

    def at(name):
        def fn(g):
            if seen[name] is None:
                seen[name] = o.w.draws - base
        return fn

    def written_by_the_board(g):          # 01EF:2AAC: AL is the new byte +2 of the dismissed manager's entry (T619's hook)
        seen['board_writes'] = g.reg('ax') & 0xFF

    g.code_hook('01EF:2AAC', written_by_the_board)
    g.code_hook(guest.KEYPRESSED, wait)
    g.code_hook('1B55:7991', at('save_at_draw'))
    g.code_hook('01EF:2AAC', at('dismissal_at_draw'))
    image, info = o.week()
    written = {n: b for n, b in g.files.items() if files_before.get(n) != sha(b)}
    offsets, position = {}, 0
    for dest, size in save.BLOCKS:
        offsets[dest] = position
        position += size
    entry = offsets['[DS:DCC8]'] + 4 * 76 + 2
    out = {'task': 'T692', 'start_image_sha256': sha(raw), 'answer': 'y', **seen, 'draws': info['draws'], 'image_sha256': info['image_sha256'],
           'with_n': {'draws': with_n['draws'], 'image_sha256': with_n['image_sha256']}, 'entry_76_byte_2': {'in_the_image_before': raw[entry], 'in_the_image_after': image[entry]},
           'files_written': []}
    for name, body in written.items():
        row = {'name_sha256': sha(name.encode()), 'extension': name.rsplit('.', 1)[-1], 'size': len(body), 'sha256': sha(body)}
        if len(body) == save.SIZE:
            row['entry_76_byte_2'] = body[entry]
        out['files_written'].append(row)
        (careers.OUT / f'seasonal-{sha(body)[:8]}').write_bytes(bytes(body))
    with open(HERE / 'season-end-yes-r0001.json', 'x') as f:
        f.write(json.dumps(out, separators=(',', ':')) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
