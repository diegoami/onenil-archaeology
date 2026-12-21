"""T340: the rule of seven small routines of the engine and the human screens: the speaker's pitch `1998:0100`, the sound `0134`, the buffer copy `093F`, a player's second record `1394`, the human-club test `1B99`, the swap of two list entries `0AB9:C3C6`
and the human club's check `0AB9:D1DD` (a model, checked against the routines' machine code).

`rule(name, args, st, script)`: `args` the words in the order pushed except the frame pointer (`093F`'s pointer is the pair (segment, offset)), `st` {'ds': the 64 KiB data segment, 'regions': {'table', 'teams', 'players', 'extra', 'bufA', 'bufB', 'lists'},
'frame': the 64 bytes around the caller's frame pointer (the byte at `bp + k` is `frame[32 + k]`), 'ax'}, `script` {stub: [answers]}: `1B55:4E0C` and `232A:076D` answer their low byte. The stubs' names are `SEG:ADDR`; they answer 0. The runtime's `26C9:0A67` (a long
division) and `24BC:0203` (a swap) run as the listing has them; an `out` is recorded as ('out', port, value). It returns (None, the calls made in order, the state after).
"""
GAME, TEAMS, PLAYERS, EXTRA, BUF_A, BUF_B = 0xD7D2, 0xD7C2, 0xD7BA, 0xD7BE, 0xD092, 0xD08A      # the far pointers in the data segment (the offset word; the segment is the word after it)
SEG = {'teams': 0x4C00, 'lists': 0xB000}                                                    # the regions' segments (the harness's)
FRAME = 32


def u16(buf, at):
    return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8


def rule(name, args, st, script):
    ds = bytearray(st['ds'])
    reg = {k: bytearray(v) for k, v in st['regions'].items()}
    frame = bytearray(st['frame'])
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def answer(stub):
        return queue[stub].pop(0) if queue.get(stub) else 0

    def stub(stub_name, *words):
        calls.append((stub_name, *words))

    def game(k):
        return reg['table'][(u16(ds, GAME) + k) & 0xFFFF]

    def team(club):                                       # the offset of the club's 0x3E-byte record
        return (u16(ds, TEAMS) + (club * 0x3E & 0xFFFF) - 0x3E) & 0xFFFF

    def sound(value):                                     # `0100`: the speaker's divisor 0x1234DD / value, written to the timer port 0x42
        if not ds[0xA2EC]:
            stub('232A:0240')
            quotient = 0x1234DD // value & 0xFFFF
            calls.append(('out', 0x42, quotient & 0xFF))
            calls.append(('out', 0x42, quotient >> 8))

    def fp(k):                                            # a byte of the caller's frame: `bp + k`
        return frame[FRAME + k]

    if name == '0100':
        sound(args[0])
    elif name == '0134':
        if game(2):
            sound(args[0])
            stub('1998:00D6', args[1])
            stub('232A:022E')
    elif name == '093F':
        seg, off = args[0]
        reg['lists'][(off) & 0xFFFF], reg['lists'][(off + 1) & 0xFFFF] = ds[0xD32], ds[0xD33]
        if not ds[0xD074]:
            stub('1998:087B', seg, off)
            row = (ds[0xD32] - 256 * (ds[0xD32] > 127)) * 0xA0 & 0xFFFF
            a = (u16(ds, BUF_A) + row + 0x90E) & 0xFFFF
            b = (u16(ds, BUF_B) + row + 0x90E) & 0xFFFF
            reg['bufB'][b], reg['bufB'][(b + 1) & 0xFFFF] = reg['bufA'][a], reg['bufA'][(a + 1) & 0xFFFF]
    elif name == '1394':
        idx = args[0]
        other = (u16(ds, EXTRA) + (idx * 0xF & 0xFFFF)) & 0xFFFF
        reg['extra'][(other + 8) & 0xFFFF] = 0
        stub('1B55:4E0C', idx)
        value = (0x14 - (answer('1B55:4E0C') & 0xFF)) & 0xFFFF
        stub('232A:076D', value)
        reg['extra'][(other + 0xE) & 0xFFFF] = answer('232A:076D') & 0xFF
    elif name == '1B99':
        a, b = args
        value = 1 if reg['teams'][(team(a) + 0x3A) & 0xFFFF] or reg['teams'][(team(b) + 0x3A) & 0xFFFF] else 0
        return value, calls, {'ds': ds, 'regions': reg, 'frame': frame}
    elif name == 'C3C6':
        def entry(select):                                # the word at index `[DS:037E]` of the list the frame's pointer `select` gives
            pointer = (FRAME + 4 * select - 0xC) & 0xFFFF
            return (u16(frame, pointer) + 2 * ds[0x37E] - 2) & 0xFFFF, u16(frame, pointer + 2)
        if frame[FRAME - 0xA]:
            frame[FRAME - 0xA] = 0
            first, second = entry(frame[FRAME - 9]), None
            pointer2 = (FRAME + 4 * frame[FRAME - 0xB] - 0xC) & 0xFFFF
            second = ((u16(frame, pointer2) + 2 * frame[FRAME - 0xC] - 2) & 0xFFFF, u16(frame, pointer2 + 2))
            for k in range(2):                            # `24BC:0203` swaps two bytes between the two entries
                a, b = (first[0] + k) & 0xFFFF, (second[0] + k) & 0xFFFF
                reg['lists'][a], reg['lists'][b] = reg['lists'][b], reg['lists'][a]
            if ds[0xD91]:
                stub('0AB9:164F')
            else:
                club = ds[(0xDCB9 + game(4)) & 0xFFFF]
                stub('1B55:7777', SEG['teams'], team(club), club)
        else:
            word_at = entry(frame[FRAME - 9])
            if u16(reg['lists'], word_at[0]):
                frame[FRAME - 0xC] = ds[0x37E]
                frame[FRAME - 0xB] = frame[FRAME - 9]
                frame[FRAME - 0xA] = 1
    elif name == 'D1DD':
        club = frame[FRAME - 4]
        if club == ds[0xDCBA]:
            reg['table'][(u16(ds, GAME) + 4) & 0xFFFF] = 1
            stub('0AB9:CBF0', 1)
        elif club == ds[0xDCBB]:
            reg['table'][(u16(ds, GAME) + 4) & 0xFFFF] = 2
            stub('0AB9:CBF0', 1)
        else:
            stub('0AB9:AD43', SEG['teams'], team(club), 0)
    else:
        raise KeyError(name)
    return None, calls, {'ds': ds, 'regions': reg, 'frame': frame}
