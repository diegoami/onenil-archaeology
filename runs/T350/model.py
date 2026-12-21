"""T350: the rule of `0AB9:BAF6(player, club)` (a model, checked against the routine's machine code).

`rule(args, rows8, rets)` returns a dict: `value` (the routine's AX), `calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order
made. `args` are the words pushed (`[player, club]`: the player is the first, at `[bp + 6]`), `rows8` the 8-byte rows `DS:D7BA` points at, `rets` each stub's answers (the value in AX, taken in turn; 0 when
the list is out).
"""
SS = 0x9000
CS = 0x0AB9
TEXT = 0xFDDE               # the routine's 0x20A-byte buffer at [bp - 0x20a]: the harness's frame pointer 0xFFE8 (the stack's top 0xFFF0, two arguments, the return, the saved BP) minus 0x20A
NAME = 0xFEDE               # the buffer at [bp - 0x10a]
POPS = {'7B19': 'ww', '0B53': 'ww', '44DC': 'w', '0BD2': 'ww', '0098': 'www'}      # the routines outside the batch: the number of words each pops, in the order pushed


class Machine:
    def __init__(self, rows8, rets):
        self.rows8 = bytes(rows8)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0


def rule(args, rows8, rets):
    m = Machine(rows8, rets)
    player, club = args
    word = 0                    # the word pushed for 0B53: AL the flag; AH the high byte of 7B19's answer when it was called, else 0
    if m.rows8[player << 3] == club:
        answer = m.stub('7B19', player, club)
        word = answer >> 8 << 8 | (answer & 0xFF != 0)
    m.stub('0B53', CS, 0xBADB)
    m.stub('44DC', player)
    m.stub('0BD2', SS, NAME)
    m.stub('0BD2', CS, 0xBAE6)
    value = m.stub('0098', word, SS, TEXT)
    return {'value': value, 'calls': m.calls}
