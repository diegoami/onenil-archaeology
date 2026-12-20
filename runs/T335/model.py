"""T335: the rule of the human's "Sell" action `1B55:66EE(pid)`: a model, checked against the routine's machine code.

A state is a dict: `p8` ({id: the 8-byte record}) and `p15` ({id: the 15-byte record}), each with the id 0 too. `sell` returns (the events the stubs would see, the byte `+0xD` afterwards): a mark of 2 is "on the transfer market".
"""
MARKED = 2
YOUTH = 0x12          # a player under 18 cannot be sold (`6715`)


def sell(state, pid, answers):
    """`answers`: the answers of the question (`232A:06E5`), in order."""
    mark = state['p15'][pid][0xD]
    events = []
    if pid == 0 or mark == MARKED:
        return events, mark                                      # 66F2-66F6, 6702-6707: no player, or already on the market: nothing
    if state['p8'][pid][1] < YOUTH:
        events.append(('notice',))                               # 671C-672A: `232A:0098(flag, "You can't sell youth players")` shows it and returns the flag: the action ends
        return events, mark
    events += [('begin',), ('name',), ('join',), ('ask',)]       # 672E-6750: the question "Sell <name>" (`26C9:0B53`, `44DC`, `0BD2`, `232A:06E5`)
    if (answers.pop(0) & 0xFF) == 0:
        return events, mark                                      # 6755-6759: no
    events += [('name',), ('join',), ('notice',)]                # 675B-6772: "<name> has been placed on the transfer market", a key
    return events, MARKED                                        # 6781: `p15[0xD] := 2`
