"""T160: the public validation of the committed JSONL (no .cache, no emulator imports)."""


def receipt_errors(lines, identity):
    """[designed: review #377, issue #386] The public validation of the committed JSONL, with no .cache:
    each row's shape and its verdict against its own digests. It replays nothing."""
    errs = []
    if not lines:
        return ['no record']
    hexd = lambda x: isinstance(x, str) and len(x) == 64 and all(c in '0123456789abcdef' for c in x)
    seen = set()
    for r in lines:
        name = f'{r.get("from")} -> {r.get("to")}'
        if (r.get('from'), r.get('to')) in seen:
            errs.append(f'{name}: recorded twice')
        seen.add((r.get('from'), r.get('to')))
        for k in ('from_sha256', 'to_sha256', 'start_state_sha256', 'final_sha256'):
            if not hexd(r.get(k)):
                errs.append(f'{name}: {k} is not a sha256')
        w = r.get('weeks')
        if not isinstance(w, list) or len(w) != r.get('weeks_played') or \
                not all(hexd(x.get('image_sha256')) for x in w):
            errs.append(f'{name}: weeks do not match weeks_played or lack an image digest')
            continue
        last = w[-1]['image_sha256'] if w else r['from_sha256']
        v = r.get('verdict')
        if v == 'stopped':
            if r.get('differing_blocks') or not r.get('stopped', {}).get('screen_line') or r['final_sha256'] != last:
                errs.append(f'{name}: the stopped pair is inconsistent')
        elif v in ('identical', 'differs'):
            if (v == 'identical') != (r['final_sha256'] == r['to_sha256']) or \
                    (v == 'identical') == bool(r.get('differing_blocks')):
                errs.append(f'{name}: the verdict contradicts its digests')
            if r['final_sha256'] != last:
                errs.append(f'{name}: the last week is not the final state')
        else:
            errs.append(f'{name}: unknown verdict {v!r}')
    want = [r for r in lines if (r.get('from'), r.get('to')) == identity]
    if not want or want[0].get('verdict') != 'identical':
        errs.append('the identity pair is not recorded identical')
    return errs
