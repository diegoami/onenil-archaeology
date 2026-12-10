"""T186 (F184): the new season's cup entrants, 06E8:0E75 with 1B55:74AF, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t186_check", ROOT / "runs/T186/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

LIST = list(range(1, 177))


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def hist(**kw):
    h = [150] * 12
    for k, v in kw.items():
        h[int(k[1:])] = v
    return h


def plus38(**kw):
    p = {c: 10 for c in range(1, 177)}
    for k, v in kw.items():
        p[int(k[1:])] = v
    return p


def test_74af_the_list_position_19_club_is_lifted_to_8_when_position_18_is_qualified():
    p = check.qualify(LIST, plus38(c18=8), hist(h0=100, h1=101, h2=102, h3=103))
    assert p[19] == 8 and p[20] == 10 and p[18] == 8
    p = check.qualify(LIST, plus38(c18=8, c19=8), hist(h0=100, h1=101, h2=102, h3=103))
    assert p[20] == 8          # the first club from 18 on with a byte above 8
    p = check.qualify(LIST, plus38(c18=9), hist(h0=100, h1=101, h2=102, h3=103))
    assert p[19] == 10         # position 18 above 8: no lift


def test_74af_the_finalists_of_the_cups_3_and_4():
    # the kind-4 pair's second club at 6: the first club gets at most 7
    p = check.qualify(LIST, plus38(c103=6, c18=9), hist(h2=102, h3=103))
    assert p[102] == 7
    p = check.qualify(LIST, plus38(c103=7, c18=9), hist(h2=102, h3=103))
    assert p[102] == 10
    # ... or the club is the one at list position 17
    p = check.qualify(LIST, plus38(c18=9), hist(h2=102, h3=17))
    assert p[102] == 7
    # the kind-3 pair's second club below 8: the first club gets at most 8
    p = check.qualify(LIST, plus38(c101=7, c18=9), hist(h0=100, h1=101))
    assert p[100] == 8 and p[101] == 7
    p = check.qualify(LIST, plus38(c101=9, c18=9), hist(h0=100, h1=101))
    assert p[100] == 10


def test_the_seeds():
    assert check.seeds(LIST, 6, set()) == [1, 2, 3, 4, 17]
    assert check.seeds(LIST, 7, {6}) == [5, 7, 8]
    assert check.seeds(LIST, 8, {10, 18}) == [9, 11, 12, 13, 14, 15, 16]


COUNTRY = {c: (40 if c <= 80 or c >= 170 else 1 + (c - 81) // 3) for c in range(1, 177)}      # the home country is 40


def model():
    img = bytearray(check.save.SIZE)
    img[check.LIST:check.LIST + 176] = bytes(LIST)
    img[check.HOME] = 40
    for c in range(1, 177):
        for w in (10, 12):
            x = check.FIX + (c - 1) * 174 + 3 * (w - 1)
            img[x:x + 3] = bytes((5, 0, 0))
    entered = set()
    for kind, quota, first, n in ((6, 1, 81, 27), (7, 1, 82, 28), (8, 2, 83, 23)):
        mem = list(dict.fromkeys(check.seeds(LIST, kind, entered)))
        mem += [first + 3 * k for k in range(32 - len(mem))]
        entered |= set(mem)
        for i in range(16):
            a, b = mem[i], mem[i + 16]
            for c, o, v1, v2 in ((a, b, 1, 0x10), (b, a, 0, 0x11)):
                x = check.FIX + (c - 1) * 174
                img[x + 27:x + 30] = bytes((kind, o, v1))
                img[x + 33:x + 36] = bytes((kind, o, v2))
    return bytes(img)


def test_the_rules_on_a_model_image_and_on_changed_copies():
    img = model()
    res = check.rules(img, LIST, plus38(), COUNTRY.get)
    assert all(not v[1] for v in res.values()), {k: v[1][:3] for k, v in res.items() if v[1]}
    assert res["R1 the entrants"][0] == 5 + 4 + 9
    for name, m in check.mutations(img, LIST, COUNTRY.get).items():
        assert any(v[1] for v in check.rules(m, LIST, plus38(), COUNTRY.get).values()), name
    # a second club of one country in the cup-6 draw (quota 1): club 82 (country 1, a cup-7 draw) swaps with the
    # cup-6 draw 90 (country 4)
    m = bytearray(img)
    for w in (10, 12):
        a, b = check.FIX + (82 - 1) * 174 + 3 * (w - 1), check.FIX + (90 - 1) * 174 + 3 * (w - 1)
        m[a:a + 3], m[b:b + 3] = bytes(m[b:b + 3]), bytes(m[a:a + 3])
    assert COUNTRY[81] == COUNTRY[82] == 1 and COUNTRY[90] == 4
    res = check.rules(bytes(m), LIST, plus38(), COUNTRY.get)
    assert (6, "country", 1) in res["R2 the draws"][1]


def test_the_quota_of_cup_8_is_two():
    img = model()
    two = lambda c: 1 if c in (83, 86) else COUNTRY[c]                  # noqa: E731
    three = lambda c: 1 if c in (83, 86, 89) else COUNTRY[c]            # noqa: E731
    assert not check.rules(img, LIST, plus38(), two)["R2 the draws"][1]
    assert (8, "country", 1) in check.rules(img, LIST, plus38(), three)["R2 the draws"][1]
