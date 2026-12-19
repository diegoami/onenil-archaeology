"""T333: the rule of the match engine's per-team set-up loop `0AB9:1539` (a model, checked against the routine's machine code).

`rule(name, args, ds, script)`: no arguments, `ds` the 64 KiB data segment (changed on a copy), `script` {stub: [answers]} for what the routine calls and the model does not compute: `1B55:0E7A(w)` (the low byte), `0AB9:13B8(t)`,
`1B55:4F89(w)` (the low byte), `0AB9:577F(t, 1)`, `0AB9:B6BD(t, 1)`, `1B55:4EBF(w)` (words) and the recorded `0AB9:1455(t, v, k)`. It returns (the calls made in order, ds).
"""
CLUBS = 0xD6E4                                 # DS:D6E4 + 2 t: the word that names team t (two teams, t = 0 and 1)
HUMAN_TEST = 0xD18                             # a byte: when non-zero a human team is picked again (`B6BD`) by the tests below
PICKS = 0xCF5E                                 # DS:CF5E + 10 t: a word per team (the pick)
SKILLS = 0x9F6                                 # DS:09F6 + k: the byte passed to `1455` for k = 2 ... 5
FIRST = 0xD56                                  # DS:0D56 + t: the first record of team t (records of 0x19 bytes from DS:CCEF)
RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x19, 0x12
TEAMS, COUNT = 2, 11                           # two teams, eleven records each (k = 1 ... 11)
SKILL_FIRST, SKILL_LAST = 2, 5
LIMIT = 0xB                                    # `577F(t, 1)` above this picks again


def word(ds, at):
    return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8


def rule(name, args, ds, script):
    if name != '1539':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    for t in range(TEAMS):
        pick = PICKS + 10 * t
        human = ask('0E7A', word(ds, CLUBS + 2 * t)) & 0xFF
        if human and ds[HUMAN_TEST]:
            again = bool(ask('4F89', word(ds, pick)) & 0xFF)
            if not again:
                again = ask('577F', t, 1) > LIMIT
            if again:
                value = ask('B6BD', t, 1) & 0xFFFF
                ds[pick], ds[pick + 1] = value & 0xFF, value >> 8
        else:
            if not human:
                value = ask('13B8', t) & 0xFFFF
                ds[pick], ds[pick + 1] = value & 0xFF, value >> 8
            for k in range(SKILL_FIRST, SKILL_LAST + 1):
                ask('1455', t, ds[SKILLS + k], k)
        for k in range(1, COUNT + 1):
            record = (RECORDS + RECORD * (ds[FIRST + t] + k)) & 0xFFFF
            ds[(record + BONUS_AT) & 0xFFFF] = (ds[(record + BONUS_AT) & 0xFFFF] + (ask('4EBF', word(ds, pick)) << 1)) & 0xFF
    return calls, ds
