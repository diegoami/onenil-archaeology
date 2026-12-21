"""T427: the rule of `1B55:6DE4` (shuffle), `1B55:6D04` (pick) and `1B55:6E40` (both, around a backup of the array), in plain Python.

The state is the oracle's: `array` (40 bytes: 20 words), `p8` / `p15` (the player records by id), `bytes` (the byte table `DS:D7AE` by id), `key` (the caller's byte `[frame-5]`), `count` (the caller's word `[frame-2]`).
`values['random']` and `values['count']` are the answers of `232A:076D(n)` (1..n) and `24BC:0259(1, byte)` in the order asked. The result is (events, array, count, p15, backup)."""


def _word(buf, i):
    return buf[2 * i] | buf[2 * i + 1] << 8


def pick(state, values):
    """`6D04`: for the entries 1..20 of the array (an entry 0 is skipped; no more than 5 picks) set the bit of the element 2 in the byte at `p15[id][0xB]` of the players that pass the draws; the caller's count counts them."""
    arr = state['array']
    p8, p15, tab = state['p8'], {k: bytearray(v) for k, v in state['p15'].items()}, state['bytes']
    queues = {k: list(v) for k, v in values.items()}
    key, count = state['key'], state['count']
    events = []
    for i in range(1, 21):
        pid = _word(arr, i - 1)
        if pid == 0 or count >= 5:
            continue
        if tab[pid][0] == key:
            continue
        r = queues['random'].pop(0)
        events.append(('random', (100,)))
        if p8[pid][4] <= r + 0xB4:
            continue
        rec = p15[pid]
        if not 0 < rec[8] < 128:           # a signed byte above 0
            continue
        ans = queues['count'].pop(0)
        events.append(('count', (rec[0xB], 1)))
        if (ans & 0xFF) == 0:
            continue
        rec[0xB] |= 2                  # `232A:00D5` includes the element 2 into the one-byte set: bit 1
        count += 1
    return events, bytes(arr), count, {k: bytes(v) for k, v in p15.items()}, None


def shuffle(state, values):
    """`6DE4`: the array is copied to the caller's backup, then 10 times two places `random(20)` (1..20) are swapped (the same place twice is no change)."""
    arr = bytearray(state['array'])
    backup = bytes(arr)
    queue = list(values['random'])
    events = []
    for _ in range(10):
        a, b = queue.pop(0), queue.pop(0)
        events += [('random', (20,)), ('random', (20,))]
        arr[2 * (a - 1):2 * a], arr[2 * (b - 1):2 * b] = bytes(arr[2 * (b - 1):2 * b]), bytes(arr[2 * (a - 1):2 * a])
    return events, bytes(arr), state['count'], {k: bytes(v) for k, v in state['p15'].items()}, backup


def wrapper(state, values):
    """`6E40`: the shuffle, then the pick on the shuffled array, then the array comes back as it was."""
    ev1, arr, count, _, backup = shuffle(state, values)
    queues = {'random': values['random'][20:], 'count': values['count']}
    ev2, _, count, p15, _ = pick(dict(state, array=arr, count=count), queues)
    return ev1 + ev2, backup, count, p15, backup
