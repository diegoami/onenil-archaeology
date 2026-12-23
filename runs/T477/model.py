"""T477: the rule of the start-up install check `1B55:7BDE()` (a model, checked against the routine's machine code).

`rule(name, args, ds, regions, script)` returns (None, the calls to the stubs in order, ds, regions). The routine takes no arguments.
`script['00A7']` gives the drive byte DOS returns to `24BC:13FA` (the current drive, 0 = A:, 1 = B:). `26B8:00A7(record)` is the DOS call (a far pointer to the routine's 0x16-byte
record on the stack, whose second byte is the function 0x19); `24BC:0702(message)` shows the message, `26C9:0116` halts (AX = the exit code; the stub returns).
"""
SS_SEG = 0x9000
CS, RECORD = 0x1B55, 0xFFCE         # the code segment; the offset of the registers record (bp - 0x16) on the stack
NAME_AT = 0xD731                    # DS:D731: the string the routine assigns, 'save1.1-0'
NAME = b'\x09save1.1-0'             # cs:7BAF, a Pascal string of nine characters (copied with a maximum of 12)
MESSAGE = 0x7BB9                    # cs:7BB9: 'Type install to install to hard disk'
FUNCTION = 0x19                     # the byte the record holds at +1: DOS function 19h, the current drive


def rule(name, args, ds, regions, script):
    if name != '7BDE':
        raise ValueError(name)
    ds = bytearray(ds)
    queue = list(script.get('00A7', []))
    if not queue:
        raise ValueError('the script is exhausted')
    drive = queue.pop(0) & 0xFF
    ds[NAME_AT:NAME_AT + len(NAME)] = NAME
    calls = [('00A7', RECORD, SS_SEG, FUNCTION)]
    if drive < 2:                                       # a floppy drive: the message, then the halt
        calls += [('0702', MESSAGE, CS), ('0116', 0)]
    return None, calls, ds, {}
