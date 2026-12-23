"""T511: the rules of the 26C9 runtime routines `139F 149C 1545 15E8 1717 171D 1736 181A 1863 1955` in plain Python.

A real number is the runtime's six-byte Real48 in (AX, BX, DX): AL the exponent (0 = zero), DH's top bit the sign; the second operand of an operation is (CX, SI, DI). The **arithmetic primitives are the original's own** (`0FB5` add,
`0FB1` subtract, `1078` multiply, `117B` divide, `11F2` compare, `121C` long to real, `1258` real to long), run unchanged: the object `ops` calls them. What is stated here is each routine's flow, its operand order and its constants.
"""
M16 = 0xFFFF
DS = 0x2864
ONE = (0x0081, 0x0000, 0x0000)                  # 1.0
MINUS_ONE = (0x0081, 0x0000, 0x8000)
LN2 = (0xD280, 0x17F7, 0x3172)                  # ln 2
LN2_LOW = (0xD27F, 0x17F7, 0x3172)              # ln 2 / 2
SQRT2 = (0xFB81, 0xF333, 0x3504)                # sqrt 2
HALF_SQRT2 = (0xFB80, 0xF333, 0x3504)           # sqrt 2 / 2
HALF_PI = (0x2181, 0xDAA2, 0x490F)              # pi / 2
SMALL_BOUND = (0x4A7E, 0xE98E, 0x0C6F)          # about 0.137: below it ArcTan needs no table angle
ERR_DOMAIN, ERR_OVERFLOW = 0xCF, 0xCD
HIT = {}


def hit(name):
    HIT[name] = HIT.get(name, 0) + 1


class Fail(Exception):
    pass


class State:
    def __init__(self, mem, ops, script=None):
        self.mem = mem                  # {(segment base): bytearray}
        self.ops = ops
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.events = []

    def rd8(self, seg, off):
        return self.mem[seg][off & M16]

    def wr16(self, seg, off, v):
        self.mem[seg][off & M16] = v & 0xFF
        self.mem[seg][off + 1 & M16] = v >> 8 & 0xFF


def error(st, code):
    hit('error %X' % code)
    st.events.append(('runerror', code, 0, 0xF000))
    return {'ax': code, 'cx': 0, 'bx': 0xF000}


def real(regs):
    return regs['ax'], regs['bx'], regs['dx']


def out(v):
    return {'ax': v[0], 'bx': v[1], 'dx': v[2]}


def exponent(v):
    return v[0] & 0xFF


def negative(v):
    return bool(v[2] & 0x8000)


def with_exponent(v, e):
    return (v[0] & 0xFF00 | e & 0xFF, v[1], v[2])


def sqrt(st, regs):
    """`139F` Sqrt(x): zero stays, a negative x is run-time error 207; otherwise Newton's y := (x / y + y) / 2 from x with its exponent halved, until the change's exponent is under (x's halved exponent) - 0x14"""
    x = real(regs)
    if exponent(x) == 0:
        hit('sqrt: zero')
        return out(x)
    if negative(x):
        return error(st, ERR_DOMAIN)
    half = (exponent(x) + 0x80) & 0xFF
    half = ((half >> 1) | (half & 0x80)) + 0x80 & 0xFF            # `add cl,0x80; sar cl,1; add cl,0x80`: the exponent halved
    limit = half - 0x14 & 0xFF
    y = with_exponent(x, half)                                    # CL was the register that held y's low byte: y0 is x with the halved exponent
    for _ in range(100):
        q = st.ops.add(st.ops.div(x, y), y)
        new = with_exponent(q, exponent(q) - 1)
        delta = st.ops.sub(new, y)
        y = new
        if exponent(delta) < limit:
            return out(y)
    raise Fail('no convergence')


def horner(st, z, table, n):
    """`1736`: P(z) = 1 + z (c[n-1] + z (c[n-2] + ... + z c[0])), the n coefficients of six bytes at CS:`table`"""
    a = st.ops.const(table)
    for k in range(n):
        if k:
            a = st.ops.add(a, st.ops.const(table + 6 * k))
        a = st.ops.mul(a, z)
    return st.ops.add(a, ONE)


def odd_poly(st, x, table, n):
    """`171D`: x P(x^2)"""
    z = st.ops.mul(x, x)
    return st.ops.mul(horner(st, z, table, n), x)


def arctan_series(st, x):
    """`1717`: the odd series of ArcTan (five coefficients at CS:16F9)"""
    return odd_poly(st, x, 0x16F9, 5)


def ln(st, regs):
    """`149C` Ln(x): x <= 0 is error 207; x = 2^k m with m in [1, 2): t = m sqrt2/2, Ln x = k ln2 + ln2/2 + 2 atanh((t - 1)/(t + 1)); a result under 2^-26 is 0"""
    x = real(regs)
    if exponent(x) == 0 or negative(x):
        return error(st, ERR_DOMAIN)
    k = exponent(x) - 0x81 & 0xFF
    m = with_exponent(x, 0x81)
    t = st.ops.mul(m, HALF_SQRT2)
    plus = st.ops.add(ONE, t)
    ratio = st.ops.div(st.ops.add(MINUS_ONE, t), plus)
    r = odd_poly(st, ratio, 0x1521, 6)
    r = with_exponent(r, exponent(r) + 1)
    r = st.ops.add(r, LN2_LOW)
    n = k - 0x100 if k & 0x80 else k
    nk = st.ops.long_to_real(n)
    total = st.ops.add(st.ops.mul(nk, LN2), r)
    if exponent(total) < 0x67:
        hit('ln: tiny result is zero')
        return out((0, 0, 0))
    return out(total)


def exp(st, regs):
    """`1545` Exp(x): |x| / ln2 = n/2 + f: 2^(n div 2) * sqrt2^(n mod 2) * P(f); a negative x takes the reciprocal; an exponent of |x|/ln2 of 0x88 or more, or an overflow of the result, is error 205"""
    x = real(regs)
    neg = negative(x)
    q = st.ops.div((x[0], x[1], x[2] & 0x7FFF), LN2)
    if exponent(q) >= 0x88:
        return error(st, ERR_OVERFLOW)
    n = st.ops.real_to_long(with_exponent(q, exponent(q) + 1), 0xFF)
    half = st.ops.long_to_real(n)
    if exponent(half):
        half = with_exponent(half, exponent(half) - 1)
    f = st.ops.sub(q, half)
    p = horner(st, f, 0x15B8, 8)
    nn = n & M16
    if nn & 1:
        hit('exp: odd half step')
        p = st.ops.mul(p, SQRT2)
    e = exponent(p) + (nn >> 1 & 0xFF)
    if e > 0xFF:
        return error(st, ERR_OVERFLOW)
    p = with_exponent(p, e)
    if neg:
        hit('exp: negative argument')
        p = st.ops.div(ONE, p)
    return out(p)


def arctan(st, regs):
    """`15E8` ArcTan(x): the sign kept aside; |x| >= 1 goes to 1/x and pi/2 - result; a larger reduced value subtracts an angle from the table at CS:16C9 first"""
    x = real(regs)
    if exponent(x) == 0:
        hit('atan: zero')
        return out(x)
    flags = 0
    if negative(x):
        flags = 1
        x = (x[0], x[1], x[2] & 0x7FFF)
    if not st.ops.less(x, ONE):
        x = st.ops.div(ONE, x)
        flags += 2
        hit('atan: reciprocal')
    if st.ops.less(x, SMALL_BOUND):
        hit('atan: small')
        r = arctan_series(st, x)
    else:
        entry = 0x16C9
        for k in range(2):
            if st.ops.less(x, st.ops.const(entry)):
                break
            entry += 0x12
        else:
            entry -= 6
        entry += 6
        hit('atan: table %X' % entry)
        c = st.ops.const(entry)
        num = st.ops.sub(x, c)
        den = st.ops.add(st.ops.mul(x, c), ONE)
        r = arctan_series(st, st.ops.div(num, den))
        r = st.ops.add(r, st.ops.const(entry + 6))
    if flags & 2:
        r = st.ops.sub(HALF_PI, r)
    if flags & 1:
        r = (r[0], r[1], r[2] | 0x8000)
    return out(r)


def poly_call(st, regs):
    return out(horner(st, real(regs), regs['di'], regs['cx']))


def odd_poly_call(st, regs):
    return out(odd_poly(st, real(regs), regs['di'], regs['cx']))


def arctan_series_call(st, regs):
    return out(arctan_series(st, real(regs)))


def randomize(st, regs):
    """`181A` Randomize: DOS function 2Ch, the hours and minutes (CX) and the seconds and hundredths (DX) become the seed at DS:A51C and DS:A51E"""
    st.events.append(('int21', {'ah': 0x2C}))
    r = dict(st.script['int21'].pop(0)['regs'])
    st.wr16(DS, 0xA51C, r['cx'])
    st.wr16(DS, 0xA51E, r['dx'])
    return {}


def parse_long(st, seg, di, cx):
    """`1863`: the signed 32-bit number at seg:di of cx characters: (failed, value, di, cx left)"""
    value = 0
    sign = 0
    if cx == 0:
        return True, value, di, cx
    if st.rd8(seg, di) in (0x2B, 0x2D):
        sign = 0xFFFF if st.rd8(seg, di) == 0x2D else 0
        di += 1
        cx -= 1
        if cx == 0:
            return True, value, di, cx
    if st.rd8(seg, di) == 0x24:
        di += 1
        cx -= 1
        if cx == 0:
            return True, value, di, cx
        hit('val: hexadecimal')
        while cx:
            c = st.rd8(seg, di)
            if c >= 0x61:
                c -= 0x20
            if 0x30 <= c <= 0x39:
                d = c - 0x30
            elif 0x41 <= c <= 0x46:
                d = c - 0x41 + 10
            else:
                return finish(st, value, sign, di, cx)
            for _ in range(4):                  # one bit at a time: a bit shifted out fails at once, the value left partly shifted
                lost = value >> 31
                value = (value << 1) & 0xFFFFFFFF
                if lost:
                    hit('val: hex overflow')
                    return True, value, di, cx
            value |= d
            di += 1
            cx -= 1
        if sign:
            value = -value & 0xFFFFFFFF
        return False, value, di, cx
    while cx:
        c = st.rd8(seg, di)
        if not 0x30 <= c <= 0x39:
            break
        if value >> 28:
            hit('val: overflow')
            return True, value, di, cx
        value = (value * 10 + c - 0x30) & 0xFFFFFFFF
        di += 1
        cx -= 1
    return finish(st, value, sign, di, cx)


def finish(st, value, sign, di, cx):
    if value == 0:
        return False, 0, di, cx
    if sign:
        value = -value & 0xFFFFFFFF
    if (sign >> 15) ^ (value >> 31):
        hit('val: out of range')
        return True, value, di, cx
    return False, value, di, cx


def val_near(st, regs):
    failed, value, di, cx = parse_long(st, regs['es'], regs['di'], regs['cx'])
    return {'ax': value & M16, 'dx': value >> 16, 'di': di & M16, 'cx': cx & M16, 'carry': failed}


def val(st, regs, args):
    """`1955` Val(s, code): leading spaces skipped, then `1863`; code is 0 when the whole string was read, else the position of the first character that was not (the value 0)"""
    sseg, soff, cseg, coff = args
    n = st.rd8(sseg, soff)
    di, cx = soff + 1, n
    while cx and st.rd8(sseg, di) == 0x20:
        di += 1
        cx -= 1
    failed, value, di, cx = parse_long(st, sseg, di, cx)
    if failed or cx:
        hit('val: code set')
        code, value = di - soff & M16, 0
    else:
        code = 0
    st.wr16(cseg, coff, code)
    return {'ax': value & M16, 'dx': value >> 16}
