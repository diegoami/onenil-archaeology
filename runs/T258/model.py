"""T258: the rule of the Insert key, `1B55:3108` (with `232A:0EC4` and the stepper `24BC:048C`, `042B`): a model, checked against the routine's machine code.

`insert_view(view, high)` is the byte `DS:0D90` (the main screen's middle-box view, F225) after the key, with `high` the byte after
the key byte `DS:DE88` (the stepper compares the word: the key code is a byte and `3108` stores only that byte). The key byte is 6 afterwards.
"""

KEY_AFTER = 6                                   # 310B: `mov byte ptr [0xde88], 6`, whatever it held


def insert_view(view, high=0):
    if high != 0:
        return view                             # 0EC4/0E60 compare the word with 5, 6, 7, 8 ...: the word is none of them
    stepped = view + 1                          # 0EF2-0EFF: the stepper with the step +1, the bounds 1 and 3 (048C -> 042B)
    return stepped if stepped <= 3 else stepped - 3 + 1 - 1   # 044A-045A: past the top it comes back to the bottom (value + step - top + bottom - 1)
