"""T482: the rules of the Pascal Real routines of segment 26C9 (models, checked against the machine code).

A Real is six bytes held in the registers AL (the exponent: 0 is zero, else the value is 1.f x 2^(e - 0x81)), AH + BX + DX (a 39-bit fraction f, low byte AH; bit 15 of DX is the sign); the second operand is
CL, CH, SI, DI. The rules work on (exponent, sign, the 40-bit mantissa with its leading 1) and give the registers back.
"""


def unpack(al, ah, bx, dx):
    """(exponent, sign, 40-bit mantissa with the leading 1) of a Real in registers."""
    return al, dx >> 15, 1 << 39 | (dx & 0x7FFF) << 24 | bx << 8 | ah


def pack(e, s, m):
    """(AX, BX, DX) of a Real: AL = exponent, AH = mantissa bits 0-7, BX = bits 8-23, DX = bits 24-38 and the sign."""
    return e | (m & 0xFF) << 8, m >> 8 & 0xFFFF, (m >> 24 & 0x7FFF) | s << 15


ZERO = (0, 0, 0)      # the registers (AX, BX, DX) of a Real that is 0


def real_add(a, b):
    """0FB5: (exponent, sign, mantissa) of a + b, or None on an exponent overflow (the carry flag)."""
    small, big = sorted((a, b), key=lambda real: real[0])
    (e1, s1, m1), (e2, s2, m2) = small, big
    d = e2 - e1
    if d >= 0x29:
        return big
    near, far = (m1 << 8) >> d, m2 << 8
    if s1 == s2:
        total, e = near + far, e2
        if total >> 48:
            total, e = total >> 1, e + 1
        total += 0x80
        if total >> 48:
            total, e = total >> 1, e + 1
        return None if e > 0xFF else (e, s2, total >> 8)
    low, high = sorted(((near, s1), (far, s2)))
    diff, sign, e = high[0] - low[0], high[1], e2
    if not diff:
        return ZERO
    while not diff >> 47:
        diff, e = diff << 1, e - 1
        if not e:
            return ZERO
    diff += 0x80
    if diff >> 48:
        diff, e = diff >> 1, e + 1
    return e, sign, diff >> 8


def real_mul(a, b):
    """1078: the product, rounded (the exponent is e1 + e2 - 0x81, one more when the product of the mantissas has 80 bits); 0 when the exponent falls to 0; None on an exponent overflow."""
    (e1, s1, m1), (e2, s2, m2) = a, b
    if 0 in (e1, e2):
        return ZERO
    product, e = m1 * m2, e1 + e2 - 0x81
    shift = 40 if product >> 79 else 39
    e += shift - 39
    mant = (product + (1 << shift - 1)) >> shift
    if mant >> 40:
        mant, e = mant >> 1, e + 1
    return None if e > 0xFF else (max(e, 0), s1 ^ s2, mant)


def real_div(a, b):
    """117B: the quotient a / b, rounded (b is not 0; the rounding never carries out of the mantissa)."""
    (e1, s1, m1), (e2, s2, m2) = a, b
    e = e1 - e2 + 0x81
    quotient = (m1 << 48) // m2
    if quotient >> 48:
        quotient >>= 1
    else:
        e -= 1
    return None if e > 0xFF else (max(e, 0), s1 ^ s2, (quotient + 0x80) >> 8)


def long_to_real(dx, ax):
    """121C: the signed 32-bit DX:AX as a Real (0 gives 0)."""
    value = dx << 16 | ax
    if value == 0:
        return ZERO
    sign = dx >> 15
    magnitude = (1 << 32) - value if sign else value
    p = magnitude.bit_length() - 1
    return 0x81 + p, sign, magnitude << 39 - p


def real_to_long(a, rounded):
    """1258: the Real as a signed 32-bit integer (rounded half up, or truncated), or None when it does not fit (the carry flag)."""
    e, s, m = a
    magnitude = ((m << e) + (rounded << 0xA7)) >> 0xA8
    if s:
        return -magnitude if magnitude <= 1 << 31 else None
    return magnitude if magnitude < 1 << 31 else None


def compare(a, b):
    """1209 / 11F2: the registers' fields (exponent, high word, middle word, low byte) compared as unsigned numbers (1209), or as Reals (11F2: signs first, a negative Real the other way round).
    Returns (carry, zero) of 1209's `cmp` and 11F2's answer."""
    def fields(regs):
        al, ah, bx, dx = regs
        return al, dx, bx, ah
    x, y = fields(a), fields(b)
    if x[0] == 0 == y[0]:
        return 0, 1
    return int(x < y), int(x == y)


def first(r):
    return unpack(r['ax'] & 0xFF, r['ax'] >> 8, r['bx'], r['dx'])


def second(r):
    return unpack(r['cx'] & 0xFF, r['cx'] >> 8, r['si'], r['di'])


def done(real):
    """The registers (AX, BX, DX, carry 0) of a result, or the carry flag 1 for None (an exponent overflow: the registers are not defined)."""
    if real is None:
        return {'cf': 1}
    ax, bx, dx = pack(*real) if real[0] else ZERO
    return {'ax': ax, 'bx': bx, 'dx': dx, 'cf': 0}


def add_rule(r, negate):
    """0FB5 (0FB1 first changes the sign of the second operand): the sum; the first operand when the second is 0, the second when the first is 0."""
    b = dict(r, di=r['di'] ^ 0x8000) if negate else r
    if b['cx'] & 0xFF == 0:
        return {'ax': r['ax'], 'bx': r['bx'], 'dx': r['dx'], 'cf': 0}
    if r['ax'] & 0xFF == 0:
        return {'ax': b['cx'], 'bx': b['si'], 'dx': b['di'], 'cf': 0}
    return done(real_add(first(r), second(b)))


def div_rule(r):
    """117B: the quotient, 0 when the dividend is 0 (the divisor is not tested here)."""
    if r['ax'] & 0xFF == 0:
        return done(ZERO)
    return done(real_div(first(r), second(r)))


def halt_on_carry(out, code):
    return {'halt': code} if out['cf'] else out


def compare_rule(r):
    """1209: the carry (the first is below the second) and zero (equal) flags."""
    carry, zero = compare((r['ax'] & 0xFF, r['ax'] >> 8, r['bx'], r['dx']), (r['cx'] & 0xFF, r['cx'] >> 8, r['si'], r['di']))
    return {'cf': carry, 'zf': zero}


def less_rule(r):
    """11F2: carry set when the first Real is below the second (zero set when they are equal, for two Reals of the same sign)."""
    if (r['dx'] ^ r['di']) & 0x8000:
        return {'cf': r['dx'] >> 15, 'zf': 0}
    out = compare_rule(r)
    if r['dx'] & 0x8000:
        return {'cf': 0, 'zf': 1} if out['zf'] else {'cf': 1 - out['cf'], 'zf': 0}
    return out


def long_rule(r):
    """121C: DX:AX as a Real; CH takes the high byte of DX (the sign), and a 0 leaves CX alone."""
    out = done(long_to_real(r['dx'], r['ax']))
    return dict(out, cx=r['cx'] if r['dx'] == 0 == r['ax'] else r['cx'] & 0xFF | r['dx'] >> 8 << 8)


def int_rule(r, rounded):
    """1258: the Real as DX:AX (rounded or truncated); the carry when it does not fit."""
    value = real_to_long(unpack(r['ax'] & 0xFF, r['ax'] >> 8, r['bx'], r['dx']), rounded)
    return {'cf': 1} if value is None else {'ax': value & 0xFFFF, 'dx': value >> 16 & 0xFFFF, 'cf': 0}


REGISTERS = ('ax', 'bx', 'cx', 'dx', 'si', 'di')
KEPT = {      # the registers a routine gives back as it found them (the others are overwritten, with values that are not stated)
    '0FB1': (), '0FB5': (), '12C6': (), '12D8': (), '117B': ('si',), '12DE': ('si',), '11F2': ('ax', 'bx', 'cx', 'dx', 'si', 'di'), '1209': ('ax', 'bx', 'cx', 'dx', 'si', 'di'),
    '121C': ('si', 'di'), '12EC': ('si', 'di'), '1258': ('si', 'di'), '12F8': ('si', 'di'), '1312': ('cx', 'si', 'di'), '131C': ('cx', 'si', 'di'), '1330': ('cx', 'si', 'di'),
}


def rule(name, r):
    """What the routine `name` gives for the registers `r` (AX, BX, CX, DX, SI, DI): the registers and flags it defines, or `{'halt': code}`."""
    out = rule_of(name, r)
    return out if 'halt' in out else dict({k: None for k in REGISTERS}, **{k: r[k] for k in KEPT[name]}, **out)      # None: the register is overwritten, its value is not stated


def rule_of(name, r):
    if name == '0FB5':
        return add_rule(r, False)
    if name == '0FB1':
        return add_rule(r, True)
    if name == '1312':
        return add_rule(r, False)
    if name == '131C':
        return add_rule(r, True)
    if name == '12C6':
        return halt_on_carry(add_rule(r, False), 0xCD)
    if name == '12D8':
        return halt_on_carry(done(real_mul(first(r), second(r))), 0xCD)
    if name in ('117B', '1330'):
        return div_rule(r)
    if name == '12DE':
        return {'halt': 0xC8} if r['cx'] & 0xFF == 0 else halt_on_carry(div_rule(r), 0xCD)
    if name == '1209':
        return compare_rule(r)
    if name == '11F2':
        return less_rule(r)
    if name in ('121C', '12EC'):
        return long_rule(r)
    if name == '1258':
        return int_rule(r, r['cx'] >> 8 != 0)
    return halt_on_carry(int_rule(r, True), 0xCF)
