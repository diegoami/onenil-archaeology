"""T352: the rule of the timer install `1998:00BA` and the word fill `232A:026C` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` for the fill `((segment, offset), count, value)`, `st` {'ds': the 64 KiB data segment, 'regions', 'frame', 'ax'}, `script` {'int21:35': [offset, segment]}: the old vector the DOS get-vector call answers (BX, ES).
The DOS calls are the harness's: a get-vector call (`int 21h`, AH 0x35) is ('int21', 0x35, AL), a set-vector call (AH 0x25) is ('int21', 0x25, AL, DS, DX); a port write is ('out', port, value).
It returns (None, the calls made in order, the state after).
"""
OLD_VECTOR = 0xD1D0                 # the four bytes the old vector is saved in: offset, segment
TIMER_VECTOR = 0x1C                 # the interrupt of the BIOS timer tick
CODE_SEG = 0x1998                   # the new handler's segment (offset 0)


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    calls = []
    if name == 'BA':
        queue = list(script.get('int21:35', []))
        offset = (queue.pop(0) if queue else 0) & 0xFFFF
        segment = (queue.pop(0) if queue else 0) & 0xFFFF
        calls.append(('int21', 0x35, TIMER_VECTOR))
        ds[OLD_VECTOR:OLD_VECTOR + 4] = offset.to_bytes(2, 'little') + segment.to_bytes(2, 'little')
        calls.append(('int21', 0x25, TIMER_VECTOR, CODE_SEG, 0))
        calls += [('out', 0x43, 0x36), ('out', 0x40, 0x00), ('out', 0x40, 0x04)]     # the timer's reload value 0x0400, low byte then high byte
    elif name == 'FILL':
        (segment, offset), count, value = args
        for i in range(count):
            at = (offset + 2 * i) & 0xFFFF
            ds[at], ds[(at + 1) & 0xFFFF] = value & 0xFF, value >> 8
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': {k: bytes(v) for k, v in st['regions'].items()}, 'frame': bytearray(st['frame'])}
