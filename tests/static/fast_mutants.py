"""What the wrong-rule tests share to run faster without dropping a case or a rule (T659).

A wrong rule is refused when the checker finds one difference from the machine code. `comparison_problems` goes on until it has five (T263: over every case), and the machine code's
answer to a case was run again for every wrong rule. `first_difference` asks the checker one case at a time, in the checker's order, and stops at the first problem; the machine code's
answers are kept and each wrong rule is compared with the same runs.

An answer is kept under the digest of the whole case. It depends besides on the oracle and the listing, which no wrong rule changes (a wrong rule replaces the source of the rule
module only). Only `first_difference` sees the kept answers: `check.machine` is put back when it returns, so the other tests of a file run the machine code themselves.
A test that changes the machine side must not call this.
"""
import hashlib
import pickle

_ANSWERS = {}


def first_difference(check, model, cases):
    """The first problem `check.comparison_problems` finds for `model` over `cases` in their order, as a list of one, or []."""
    machine = check.machine
    if check.__name__ not in _ANSWERS:                  # one file's answers at a time: a CI chunk is one process over many files
        _ANSWERS.clear()
        _ANSWERS[check.__name__] = {}
    answers = _ANSWERS[check.__name__]

    def kept(*case):
        key = hashlib.sha256(pickle.dumps(case, pickle.HIGHEST_PROTOCOL)).digest()
        answer = answers.get(key)
        if answer is None:
            answer = answers[key] = pickle.dumps(machine(*case), pickle.HIGHEST_PROTOCOL)
        return pickle.loads(answer)                     # a fresh copy each time: nothing a comparison does to it reaches the next one

    check.machine = kept
    try:
        for case in cases:
            problems = check.comparison_problems(model=model, cases=[case])
            if problems:
                return problems[:1]
        return []
    finally:
        check.machine = machine
