"""T587: plain readings of the contract dialog `0AB9:C0A3` with `BD5B` and `BEA4`, and of `1998:0D79`."""

import struct

DS_SEG = 0x2864
M32 = 0xFFFFFFFF


def signed16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def signed32(v):
    return int.from_bytes((v & M32).to_bytes(4, 'little'), 'little', signed=True)


def quotient(a, b):
    """the signed divide, truncating toward zero"""
    return int(a / b)


class World:
    """the data segment and the regions its pointers name, writable, with the environment of the stubbed routines"""

    def __init__(self, oracle, ds, regions, keys):
        self.o = oracle
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.env = oracle.Env(keys, self)
        self.local = {}                       # the dialog sets every one before its first drawing
        self.al = None

    def write(self, seg, off, data):
        buf = self.ds if seg == DS_SEG else self.r[next(n for n, (_, at) in self.o.REGIONS.items() if at == seg)]
        for i, b in enumerate(data):
            buf[(off + i) & 0xFFFF] = b

    def pointed(self, at):
        """the segment and offset the pointer variable at `DS:at` names"""
        off, seg = struct.unpack_from('<HH', self.ds, at)
        return seg, off

    def read(self, seg, off, n):
        buf = self.ds if seg == DS_SEG else self.r[next(n2 for n2, (_, at) in self.o.REGIONS.items() if at == seg)]
        return bytes(buf[(off + i) & 0xFFFF] for i in range(n))

    def byte(self, region, at):
        return self.r[region][at]

    def word(self, region, at):
        return self.r[region][at] | self.r[region][at + 1] << 8

    def long(self, region, at):
        return self.word(region, at) | self.word(region, at + 2) << 16

    def put_long(self, region, at, value):
        self.r[region][at:at + 4] = (value & M32).to_bytes(4, 'little')

    def locals_now(self):
        return [self.local[name] & (256 ** n - 1) for name, _, n in self.o.LOCALS]

    def stub(self, key, *args):
        self.env.call(key, list(args))

    def random(self, n):
        """`232A:076D` through `24BC:0D01` and `0CDC`: the seed steps; the answer is 1 .. n"""
        seed = (self.word('seed', 0) * 0x7ABD + 0x1B0F) & 0xFFFF
        self.r['seed'][0:2] = seed.to_bytes(2, 'little')
        return ((seed * n) >> 16) + 1

    def table(self, v):
        """`DS:9828`: the word of a wage code"""
        at = (0x9828 + 2 * v) & 0xFFFF
        return self.ds[at] | self.ds[at + 1] << 8


def wage_0d79(w, v):
    """`1998:0D79(v)`: a hundred times the table word of the code"""
    return w.table(v) * 100


def wage_483c(w, v):
    """`1B55:483C(v)`: twice the table word, in 16 bits"""
    return (2 * w.table(v)) & 0xFFFF


def name_44dc(w, pid):
    """`1B55:44DC`: the player's name, the bytes between two offsets, at most 10"""
    start, end = w.word('offsets', 2 * pid), w.word('offsets', 2 * pid + 2)
    return bytes(w.r['names'][start:end])[:10]


def message_0098(w, flag, text):
    """`232A:0098`: show the message (at most 80 characters) when the flag is set; the answer is the flag"""
    if flag:
        w.stub((0x24BC, 0x0702), text.hex())                    # no message here reaches the 80 characters it is cut to
    return flag


def rank_265b(w, club):
    """`265B`: 0xB1 - rec[0x33] + 0x10 - the place (byte +36h, else byte 5 of the first player's 8-byte entry)"""
    rec = 62 * (club - 1) & 0xFFFF
    place = w.byte('clubs', rec + 0x36)
    if not place:
        place = w.byte('p8', 8 * w.word('clubs', rec) + 5)
    return (0xB1 - w.byte('clubs', rec + 0x33) + 0x10 - place) & 0xFFFF


def value_35f5(w, club):
    """`35F5`: ((rank + the rating of the staff entry of word +30h) / 2) * 10000"""
    staff = w.word('clubs', (62 * (club - 1) & 0xFFFF) + 0x30)
    total = (rank_265b(w, club) + w.byte('staff', (4 * staff + 2) & 0xFFFF)) & 0xFFFF
    return (quotient(signed16(total), 2) * 10000) & M32


def wants_to_leave_baf6(w, pid, club):
    """`BAF6`: a player of the club whose byte 4 is 80 above the club's rank says he wants to leave"""
    leaving = signed16(w.byte('p8', 8 * pid + 4) + 0xFFB0) > signed16(rank_265b(w, club))
    return message_0098(w, int(leaving), b'REJECTED: ' + name_44dc(w, pid) + b' wants to leave')


def no_money_3875(w, amount, m):
    """`3875(amount, m)`: the funds less the pending fees, plus the pending income, less the amount, below -(overdraft) - 20000"""
    at = (0x5E * m - 0x5E) & 0xFFFF
    funds = w.long('money', at + 0x52) - w.long('money', at + 0x32) - w.long('money', at + 0x3A) + w.long('money', at + 0x2A)
    overdraft = 2 * value_35f5(w, w.ds[0xDCB9 + m])
    short = signed32(funds - amount) < signed32(-overdraft - 20000)
    return message_0098(w, int(short), b"Your chairman won't release the money")


def adjust_0e60(w, name, most):
    """`232A:0E60` for the codes `0EC4` passes on: 9 and 11 set 1, 10 and 12 set `most`"""
    code = w.ds[0xDE88]                   # read as a word; DS:DE89 is 0 (a non-zero one leaves every field where it is)
    if code in (9, 11):
        w.local[name] = 1
    elif code in (10, 12):
        w.local[name] = most & 0xFF


def adjust_0ec4(w, name, most):
    """`232A:0EC4`: keys 5, 7 (down) and 6, 8 (up) wrap round 1 .. most; the others as `0E60`"""
    code = w.ds[0xDE88]                   # read as a word; DS:DE89 is 0 (a non-zero one leaves every field where it is)
    if code not in (5, 6, 7, 8):
        adjust_0e60(w, name, most)
        return
    delta = -1 if code in (5, 7) else 1
    most &= 0xFF
    v = w.local[name] + delta
    if v > most:
        v -= most
    elif v < 1:
        v += most
    w.local[name] = v & 0xFF


def keys_bd5b(w):
    """`BD5B`: the keys of the field in hand"""
    field = w.local['field']
    if field == 1:
        adjust_0ec4(w, 'length', 4)         # its swap of 7 and 8 for 5 and 6 changes nothing: both lower, both raise
    elif field == 2:
        swap = {5: 6, 6: 5}.get(w.ds[0xDE88])
        if swap:
            w.ds[0xDE88] = swap
        adjust_0ec4(w, 'code', 0xFF)
    elif field == 3:
        w.local['flag'] = int(not w.local['flag'])
    elif field == 4:
        code = w.ds[0xDE88]
        if code in range(5, 13):
            step = signed16(w.ds[0x0CB2 + 2 * code] | w.ds[0x0CB2 + 2 * code + 1] << 8)
            fee = signed32(w.local['fee'] + step)
            w.local['fee'] = min(max(fee, 0), 1000000)


def judge_bea4(w, pid, bid):
    """`BEA4(pid)`: whether the player takes the terms in hand"""
    m = w.byte('game', 4)
    own = w.ds[0xDCB9 + m] == w.byte('p8', 8 * pid)
    if own and wants_to_leave_baf6(w, pid, w.ds[0xDCB9 + m]):
        w.local['round'] = w.local['rounds']
        return 0
    want = signed32(w.local['wage']) // 4 + wage_483c(w, w.local['most']) * 58
    offer = quotient(signed32(w.local['fee']), w.local['length']) + wage_483c(w, w.local['code']) * 58
    refused = message_0098(w, int(offer < want), b'REJECTED: not enough money offered')
    if not refused:
        abroad = w.byte('p8', 8 * pid + 4) > 0xB4 and not w.local['flag'] and w.byte('p8', 8 * pid + 5) != 8
        refused = message_0098(w, int(abroad), b'REJECTED: internationals demanded')
    if not refused:
        m = w.byte('game', 4)
        cost = (wage_483c(w, w.local['code']) * 58 + w.local['fee'] + bid) & M32
        refused = no_money_3875(w, cost, m)
    if refused:
        return 0
    w.stub((0x24BC, 0x0702), b'CONTRACT ACCEPTED'.hex())
    return 1


def sign_6507(w, pid, weeks, code, flag):
    """`6507`: the contract's counter and code, the mark cleared, the flag bit"""
    at = 15 * pid
    w.r['p15'][at + 0x0D] = 0
    w.r['p15'][at + 0x0C] = weeks & 0xFF
    w.r['p15'][at + 9] = code & 0xFF
    w.r['p15'][at + 0x0B] = w.r['p15'][at + 0x0B] | 1 if flag else w.r['p15'][at + 0x0B] & 0xFE


def dialog_c0a3(w, pid, bid, garbage):
    """`C0A3(pid, bid)`: the contract dialog; the answer is whether a contract was signed"""
    w.al = garbage
    if not pid:
        return
    w.al = 0
    young = int(w.byte('p8', 8 * pid + 1) < 0x12)
    if message_0098(w, young, name_44dc(w, pid) + b' is not 18 yet'):
        return
    w.ds[0x9A2A] = 0
    w.stub((0x0AB9, 0x95B3), pid)
    local = w.local
    local['length'] = 1 if w.byte('p8', 8 * pid + 1) > w.byte('p8', 8 * pid + 2) else w.random(4)
    skill, code, weeks = w.byte('p8', 8 * pid + 4), w.byte('p15', 15 * pid + 9), w.byte('p15', 15 * pid + 0x0C)
    local['code'] = max(code, skill) if weeks > 10 else skill

    def asked():
        a, b = w.random(6), w.random(6)
        return max(4, min(255, skill + a - b))

    local['most'] = max(asked(), local['code']) if weeks > 10 else asked()
    local['flag'] = w.word('p15', 15 * pid + 0x0B) & 1
    if weeks >= 0x3A and w.ds[0xDCB9 + w.byte('game', 4)] == w.byte('p8', 8 * pid):
        local['fee'] = local['wage'] = 0
    else:
        local['fee'] = wage_0d79(w, skill)
        local['wage'] = wage_0d79(w, local['most'])
    local['round'] = 0
    local['rounds'] = w.random(3) + 2
    while True:
        local['round'] += 1
        local['field'] = 1
        while True:
            w.stub((0x0AB9, 0xBBE2), *w.locals_now())
            w.write(*w.pointed(0xDD58), w.read(*w.pointed(0xDD5C), 0xFA0))
            w.stub((0x232A, 0x099B))
            key = w.ds[0xDE88]
            if key == 0x0D:
                w.ds[0x9A2A] = int(not w.ds[0x9A2A])
                w.stub((0x0AB9, 0x95B3), pid)
            elif key == 2:                                  # forward; on the fifth field the round ends
                if local['field'] == 5:
                    break
                local['field'] += 1
            elif key == 1:                                  # back; on the first field the dialog ends
                if local['field'] == 1:
                    return
                local['field'] -= 1
            else:
                keys_bd5b(w)
        accepted = judge_bea4(w, pid, bid)
        if accepted or local['round'] == local['rounds']:
            break
    w.al = accepted
    text = 0x16C0 if accepted else 0x1660
    w.stub((0x0AB9, 0xC056), DS_SEG, text, *w.locals_now())
    if accepted:
        sign_6507(w, pid, local['length'] * 58, local['code'], local['flag'])
        at = (0x5E * w.byte('game', 4) - 0x24) & 0xFFFF
        w.put_long('money', at, w.long('money', at) + local['fee'])
