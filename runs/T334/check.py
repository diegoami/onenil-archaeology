#!/usr/bin/env python3
"""T334: the goal scheduler of the match `0AB9:DD02` (the minutes of the goals the score still needs, the scorers chosen by draws, the goal routine, the tail): the listing it is run from, the rule against the record.

    python3 runs/T334/check.py --check       the listing (the digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random states
                                             (the data windows, the 15-byte rows, the calls to the routines outside the batch with their words, the stack), the record
    python3 runs/T334/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't334_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'DD02'): ('seg_0AB9_21.asm', '69cd75852770ab2b027da84af5ba678c9021fd8fca021609b522087d524edd73', 317),
}
CITED = [   # (file, address, the listing's text): every instruction of `DD02`, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_21.asm', 'DD02', 'enter 0x2e, 0'),
    ('seg_0AB9_21.asm', 'DD06', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_21.asm', 'DD0A', 'push es'),
    ('seg_0AB9_21.asm', 'DD0B', 'push di'),
    ('seg_0AB9_21.asm', 'DD0C', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_21.asm', 'DD10', 'push es'),
    ('seg_0AB9_21.asm', 'DD11', 'push di'),
    ('seg_0AB9_21.asm', 'DD12', 'push 0xfa0'),
    ('seg_0AB9_21.asm', 'DD15', 'call far 26C9:0A12'),
    ('seg_0AB9_21.asm', 'DD1A', 'mov byte ptr [0xd0b8], 1'),
    ('seg_0AB9_21.asm', 'DD1F', 'mov byte ptr [bp - 0x26], 0'),
    ('seg_0AB9_21.asm', 'DD23', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'DD25', 'mov word ptr [0xd0b0], ax'),
    ('seg_0AB9_21.asm', 'DD28', 'mov ax, word ptr [0xd0c4]'),
    ('seg_0AB9_21.asm', 'DD2B', 'xchg ah, al'),
    ('seg_0AB9_21.asm', 'DD2D', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_21.asm', 'DD30', 'lea di, [bp - 0x1a]'),
    ('seg_0AB9_21.asm', 'DD33', 'push ss'),
    ('seg_0AB9_21.asm', 'DD34', 'push di'),
    ('seg_0AB9_21.asm', 'DD35', 'push 0x16'),
    ('seg_0AB9_21.asm', 'DD37', 'push 0'),
    ('seg_0AB9_21.asm', 'DD39', 'call far 24BC:0222'),
    ('seg_0AB9_21.asm', 'DD3E', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'DD41', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_21.asm', 'DD44', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'DD46', 'mov word ptr [0xd086], ax'),
    ('seg_0AB9_21.asm', 'DD49', 'push word ptr [0xd6e6]'),
    ('seg_0AB9_21.asm', 'DD4D', 'push 0'),
    ('seg_0AB9_21.asm', 'DD4F', 'mov al, byte ptr [0xd29]'),
    ('seg_0AB9_21.asm', 'DD52', 'push ax'),
    ('seg_0AB9_21.asm', 'DD53', 'call far 1B55:50EB'),
    ('seg_0AB9_21.asm', 'DD58', 'push word ptr [0xd6e4]'),
    ('seg_0AB9_21.asm', 'DD5C', 'push 1'),
    ('seg_0AB9_21.asm', 'DD5E', 'push 0'),
    ('seg_0AB9_21.asm', 'DD60', 'call far 1B55:50EB'),
    ('seg_0AB9_21.asm', 'DD65', 'cmp byte ptr [0xd0ac], 0xf'),
    ('seg_0AB9_21.asm', 'DD6A', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DD6C', 'jne 0xdd6f'),
    ('seg_0AB9_21.asm', 'DD6E', 'inc ax'),
    ('seg_0AB9_21.asm', 'DD6F', 'cwde'),
    ('seg_0AB9_21.asm', 'DD70', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DD72', 'mov al, byte ptr [di + 0xcfe]'),
    ('seg_0AB9_21.asm', 'DD76', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DD78', 'push ax'),
    ('seg_0AB9_21.asm', 'DD79', 'call 0xd983'),
    ('seg_0AB9_21.asm', 'DD7C', 'mov word ptr [bp - 0x22], 1'),
    ('seg_0AB9_21.asm', 'DD81', 'jmp 0xdd86'),
    ('seg_0AB9_21.asm', 'DD83', 'inc word ptr [bp - 0x22]'),
    ('seg_0AB9_21.asm', 'DD86', 'mov di, word ptr [bp - 0x22]'),
    ('seg_0AB9_21.asm', 'DD89', 'mov al, byte ptr [di - 0x2f7b]'),
    ('seg_0AB9_21.asm', 'DD8D', 'mov di, word ptr [bp - 0x22]'),
    ('seg_0AB9_21.asm', 'DD90', 'cmp al, byte ptr [bp + di - 3]'),
    ('seg_0AB9_21.asm', 'DD93', 'ja 0xdd98'),
    ('seg_0AB9_21.asm', 'DD95', 'jmp 0xdf2c'),
    ('seg_0AB9_21.asm', 'DD98', 'mov di, word ptr [bp - 0x22]'),
    ('seg_0AB9_21.asm', 'DD9B', 'mov al, byte ptr [bp + di - 3]'),
    ('seg_0AB9_21.asm', 'DD9E', 'mov di, word ptr [bp - 0x22]'),
    ('seg_0AB9_21.asm', 'DDA1', 'sub byte ptr [di - 0x2f7b], al'),
    ('seg_0AB9_21.asm', 'DDA5', 'mov word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DDAA', 'jmp 0xddaf'),
    ('seg_0AB9_21.asm', 'DDAC', 'inc word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DDAF', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DDB2', 'mov al, byte ptr [di - 0x2f7b]'),
    ('seg_0AB9_21.asm', 'DDB6', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DDB8', 'mov word ptr [bp - 0x28], ax'),
    ('seg_0AB9_21.asm', 'DDBB', 'mov ax, 1'),
    ('seg_0AB9_21.asm', 'DDBE', 'cmp ax, word ptr [bp - 0x28]'),
    ('seg_0AB9_21.asm', 'DDC1', 'ja 0xddfa'),
    ('seg_0AB9_21.asm', 'DDC3', 'mov word ptr [bp - 0x1e], ax'),
    ('seg_0AB9_21.asm', 'DDC6', 'jmp 0xddcb'),
    ('seg_0AB9_21.asm', 'DDC8', 'inc word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DDCB', 'cmp byte ptr [0xd0ac], 0xf'),
    ('seg_0AB9_21.asm', 'DDD0', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DDD2', 'jne 0xddd5'),
    ('seg_0AB9_21.asm', 'DDD4', 'inc ax'),
    ('seg_0AB9_21.asm', 'DDD5', 'cwde'),
    ('seg_0AB9_21.asm', 'DDD6', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DDD8', 'mov al, byte ptr [di + 0xd00]'),
    ('seg_0AB9_21.asm', 'DDDC', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DDDE', 'push ax'),
    ('seg_0AB9_21.asm', 'DDDF', 'call far 232A:076D'),
    ('seg_0AB9_21.asm', 'DDE4', 'mov dl, al'),
    ('seg_0AB9_21.asm', 'DDE6', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DDE9', 'imul di, word ptr [bp - 0x1c], 0xb'),
    ('seg_0AB9_21.asm', 'DDED', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DDEF', 'mov byte ptr [bp + di - 0x26], dl'),
    ('seg_0AB9_21.asm', 'DDF2', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DDF5', 'cmp ax, word ptr [bp - 0x28]'),
    ('seg_0AB9_21.asm', 'DDF8', 'jne 0xddc8'),
    ('seg_0AB9_21.asm', 'DDFA', 'cmp word ptr [bp - 0x1c], 2'),
    ('seg_0AB9_21.asm', 'DDFE', 'jne 0xddac'),
    ('seg_0AB9_21.asm', 'DE00', 'mov word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DE05', 'jmp 0xde0a'),
    ('seg_0AB9_21.asm', 'DE07', 'inc word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE0A', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE0D', 'mov al, byte ptr [di - 0x2f7b]'),
    ('seg_0AB9_21.asm', 'DE11', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DE13', 'mov word ptr [bp - 0x28], ax'),
    ('seg_0AB9_21.asm', 'DE16', 'mov ax, 1'),
    ('seg_0AB9_21.asm', 'DE19', 'cmp ax, word ptr [bp - 0x28]'),
    ('seg_0AB9_21.asm', 'DE1C', 'jbe 0xde21'),
    ('seg_0AB9_21.asm', 'DE1E', 'jmp 0xdf23'),
    ('seg_0AB9_21.asm', 'DE21', 'mov word ptr [bp - 0x1e], ax'),
    ('seg_0AB9_21.asm', 'DE24', 'jmp 0xde29'),
    ('seg_0AB9_21.asm', 'DE26', 'inc word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DE29', 'cmp byte ptr [bp - 0x26], 0'),
    ('seg_0AB9_21.asm', 'DE2D', 'je 0xde32'),
    ('seg_0AB9_21.asm', 'DE2F', 'jmp 0xdf18'),
    ('seg_0AB9_21.asm', 'DE32', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DE35', 'imul di, word ptr [bp - 0x1c], 0xb'),
    ('seg_0AB9_21.asm', 'DE39', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DE3B', 'mov al, byte ptr [bp + di - 0x26]'),
    ('seg_0AB9_21.asm', 'DE3E', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DE40', 'cmp ax, word ptr [0xd0b2]'),
    ('seg_0AB9_21.asm', 'DE44', 'je 0xde49'),
    ('seg_0AB9_21.asm', 'DE46', 'jmp 0xdf18'),
    ('seg_0AB9_21.asm', 'DE49', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE4C', 'cmp byte ptr [bp + di - 3], 0xf'),
    ('seg_0AB9_21.asm', 'DE50', 'jb 0xde55'),
    ('seg_0AB9_21.asm', 'DE52', 'jmp 0xdf18'),
    ('seg_0AB9_21.asm', 'DE55', 'push 0x1e'),
    ('seg_0AB9_21.asm', 'DE57', 'call far 232A:076D'),
    ('seg_0AB9_21.asm', 'DE5C', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DE5E', 'mov al, byte ptr [di + 0xcdf]'),
    ('seg_0AB9_21.asm', 'DE62', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DE64', 'mov word ptr [bp - 0x24], ax'),
    ('seg_0AB9_21.asm', 'DE67', 'mov ax, word ptr [bp - 0x24]'),
    ('seg_0AB9_21.asm', 'DE6A', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'DE6C', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'DE6E', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DE72', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DE74', 'jne 0xde77'),
    ('seg_0AB9_21.asm', 'DE76', 'inc ax'),
    ('seg_0AB9_21.asm', 'DE77', 'cwde'),
    ('seg_0AB9_21.asm', 'DE78', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DE7A', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'DE7C', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'DE81', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'DE85', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DE87', 'add di, dx'),
    ('seg_0AB9_21.asm', 'DE89', 'push word ptr es:[di - 0x40]'),
    ('seg_0AB9_21.asm', 'DE8D', 'call far 1B55:4F89'),
    ('seg_0AB9_21.asm', 'DE92', 'or al, al'),
    ('seg_0AB9_21.asm', 'DE94', 'jne 0xde55'),
    ('seg_0AB9_21.asm', 'DE96', 'mov di, word ptr [bp - 0x1c]'),
    ('seg_0AB9_21.asm', 'DE99', 'inc byte ptr [bp + di - 3]'),
    ('seg_0AB9_21.asm', 'DE9C', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEA0', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEA2', 'jne 0xdea5'),
    ('seg_0AB9_21.asm', 'DEA4', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEA5', 'cwde'),
    ('seg_0AB9_21.asm', 'DEA6', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DEA8', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'DEAA', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'DEAF', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'DEB3', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DEB5', 'add di, 0xffc2'),
    ('seg_0AB9_21.asm', 'DEB9', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_21.asm', 'DEBC', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_21.asm', 'DEBF', 'mov ax, word ptr [bp - 0x24]'),
    ('seg_0AB9_21.asm', 'DEC2', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'DEC4', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DEC6', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_21.asm', 'DECA', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_21.asm', 'DECD', 'push es'),
    ('seg_0AB9_21.asm', 'DECE', 'push di'),
    ('seg_0AB9_21.asm', 'DECF', 'call far 1B55:5C6E'),
    ('seg_0AB9_21.asm', 'DED4', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'DED6', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEDA', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEDC', 'jne 0xdedf'),
    ('seg_0AB9_21.asm', 'DEDE', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEDF', 'cwde'),
    ('seg_0AB9_21.asm', 'DEE0', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'DEE2', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_21.asm', 'DEE6', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DEE8', 'add ax, dx'),
    ('seg_0AB9_21.asm', 'DEEA', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_21.asm', 'DEED', 'cmp word ptr [bp - 0x1c], 1'),
    ('seg_0AB9_21.asm', 'DEF1', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'DEF3', 'jne 0xdef6'),
    ('seg_0AB9_21.asm', 'DEF5', 'inc ax'),
    ('seg_0AB9_21.asm', 'DEF6', 'push ax'),
    ('seg_0AB9_21.asm', 'DEF7', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_21.asm', 'DEFA', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DEFC', 'push ax'),
    ('seg_0AB9_21.asm', 'DEFD', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DF00', 'imul di, word ptr [bp - 0x1c], 0xb'),
    ('seg_0AB9_21.asm', 'DF04', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DF06', 'mov al, byte ptr [bp + di - 0x26]'),
    ('seg_0AB9_21.asm', 'DF09', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DF0B', 'push ax'),
    ('seg_0AB9_21.asm', 'DF0C', 'call 0x15083'),
    ('seg_0AB9_21.asm', 'DF0F', 'mov byte ptr [bp - 0x26], 1'),
    ('seg_0AB9_21.asm', 'DF13', 'mov word ptr [bp - 0x22], 2'),
    ('seg_0AB9_21.asm', 'DF18', 'mov ax, word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DF1B', 'cmp ax, word ptr [bp - 0x28]'),
    ('seg_0AB9_21.asm', 'DF1E', 'je 0xdf23'),
    ('seg_0AB9_21.asm', 'DF20', 'jmp 0xde26'),
    ('seg_0AB9_21.asm', 'DF23', 'cmp word ptr [bp - 0x1c], 2'),
    ('seg_0AB9_21.asm', 'DF27', 'je 0xdf2c'),
    ('seg_0AB9_21.asm', 'DF29', 'jmp 0xde07'),
    ('seg_0AB9_21.asm', 'DF2C', 'cmp word ptr [bp - 0x22], 2'),
    ('seg_0AB9_21.asm', 'DF30', 'je 0xdf35'),
    ('seg_0AB9_21.asm', 'DF32', 'jmp 0xdd83'),
    ('seg_0AB9_21.asm', 'DF35', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_21.asm', 'DF38', 'mov word ptr [0xd086], ax'),
    ('seg_0AB9_21.asm', 'DF3B', 'mov ax, word ptr [0xd086]'),
    ('seg_0AB9_21.asm', 'DF3E', 'xchg ah, al'),
    ('seg_0AB9_21.asm', 'DF40', 'mov word ptr [0xd0c4], ax'),
    ('seg_0AB9_21.asm', 'DF43', 'push word ptr [0xd086]'),
    ('seg_0AB9_21.asm', 'DF47', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_21.asm', 'DF4B', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_21.asm', 'DF4E', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'DF50', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'DF52', 'imul ax, word ptr [0xd6e6], 0x3a'),
    ('seg_0AB9_21.asm', 'DF57', 'les di, ptr [0xd7ce]'),
    ('seg_0AB9_21.asm', 'DF5B', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DF5D', 'add di, dx'),
    ('seg_0AB9_21.asm', 'DF5F', 'add di, 0xffc5'),
    ('seg_0AB9_21.asm', 'DF63', 'push es'),
    ('seg_0AB9_21.asm', 'DF64', 'push di'),
    ('seg_0AB9_21.asm', 'DF65', 'call far 232A:01C5'),
    ('seg_0AB9_21.asm', 'DF6A', 'push word ptr [0xd0ae]'),
    ('seg_0AB9_21.asm', 'DF6E', 'push 3'),
    ('seg_0AB9_21.asm', 'DF70', 'call 0x100d6'),
    ('seg_0AB9_21.asm', 'DF73', 'mov di, 0xdd58'),
    ('seg_0AB9_21.asm', 'DF76', 'push ds'),
    ('seg_0AB9_21.asm', 'DF77', 'push di'),
    ('seg_0AB9_21.asm', 'DF78', 'call far 1998:02DF'),
    ('seg_0AB9_21.asm', 'DF7D', 'mov word ptr [bp - 0x1e], 1'),
    ('seg_0AB9_21.asm', 'DF82', 'jmp 0xdf87'),
    ('seg_0AB9_21.asm', 'DF84', 'inc word ptr [bp - 0x1e]'),
    ('seg_0AB9_21.asm', 'DF87', 'imul di, word ptr [bp - 0x1e], 0x19'),
    ('seg_0AB9_21.asm', 'DF8B', 'add di, 0xccef'),
    ('seg_0AB9_21.asm', 'DF8F', 'push ds'),
    ('seg_0AB9_21.asm', 'DF90', 'pop es'),
    ('seg_0AB9_21.asm', 'DF91', 'mov word ptr [bp - 0x2a], di'),
    ('seg_0AB9_21.asm', 'DF94', 'mov word ptr [bp - 0x28], es'),
    ('seg_0AB9_21.asm', 'DF97', 'push es'),
    ('seg_0AB9_21.asm', 'DF98', 'push di'),
    ('seg_0AB9_21.asm', 'DF99', 'push cs'),
    ('seg_0AB9_21.asm', 'DF9A', 'call 0x11ca1'),
    ('seg_0AB9_21.asm', 'DF9D', 'or al, al'),
    ('seg_0AB9_21.asm', 'DF9F', 'je 0xdfad'),
    ('seg_0AB9_21.asm', 'DFA1', 'les di, ptr [bp - 0x2a]'),
    ('seg_0AB9_21.asm', 'DFA4', 'push es'),
    ('seg_0AB9_21.asm', 'DFA5', 'push di'),
    ('seg_0AB9_21.asm', 'DFA6', 'call far 1998:093F'),
    ('seg_0AB9_21.asm', 'DFAB', 'jmp 0xdfd5'),
    ('seg_0AB9_21.asm', 'DFAD', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_21.asm', 'DFB0', 'xor dx, dx'),
    ('seg_0AB9_21.asm', 'DFB2', 'mov cx, 5'),
    ('seg_0AB9_21.asm', 'DFB5', 'div cx'),
    ('seg_0AB9_21.asm', 'DFB7', 'xchg dx, ax'),
    ('seg_0AB9_21.asm', 'DFB8', 'or ax, ax'),
    ('seg_0AB9_21.asm', 'DFBA', 'jne 0xdfd5'),
    ('seg_0AB9_21.asm', 'DFBC', 'les di, ptr [bp - 0x2a]'),
    ('seg_0AB9_21.asm', 'DFBF', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_21.asm', 'DFC4', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_21.asm', 'DFC8', 'add di, ax'),
    ('seg_0AB9_21.asm', 'DFCA', 'cmp byte ptr es:[di + 8], 1'),
    ('seg_0AB9_21.asm', 'DFCF', 'jle 0xdfd5'),
    ('seg_0AB9_21.asm', 'DFD1', 'dec byte ptr es:[di + 8]'),
    ('seg_0AB9_21.asm', 'DFD5', 'cmp word ptr [bp - 0x1e], 0x16'),
    ('seg_0AB9_21.asm', 'DFD9', 'jne 0xdf84'),
    ('seg_0AB9_21.asm', 'DFDB', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_21.asm', 'DFE0', 'je 0xdfec'),
    ('seg_0AB9_21.asm', 'DFE2', 'cmp byte ptr [bp - 0x26], 0'),
    ('seg_0AB9_21.asm', 'DFE6', 'jne 0xdfec'),
    ('seg_0AB9_21.asm', 'DFE8', 'push bp'),
    ('seg_0AB9_21.asm', 'DFE9', 'call 0xdbc6'),
    ('seg_0AB9_21.asm', 'DFEC', 'cmp byte ptr [bp - 0x26], 0'),
    ('seg_0AB9_21.asm', 'DFF0', 'jne 0xdff7'),
    ('seg_0AB9_21.asm', 'DFF2', 'call 0x6b2f'),
    ('seg_0AB9_21.asm', 'DFF5', 'jmp 0xe003'),
    ('seg_0AB9_21.asm', 'DFF7', 'push 0'),
    ('seg_0AB9_21.asm', 'DFF9', 'push 1'),
    ('seg_0AB9_21.asm', 'DFFB', 'call far 1998:045C'),
    ('seg_0AB9_21.asm', 'E000', 'call 0x152b6'),
    ('seg_0AB9_21.asm', 'E003', 'call 0x78b7'),
    ('seg_0AB9_21.asm', 'E006', 'leave'),
    ('seg_0AB9_21.asm', 'E007', 'ret'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
    ('seg_1B55_08.asm', '5281', 'retf 6'),
    ('seg_0AB9_20.asm', 'DA3E', 'ret 2'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
    ('seg_1B55_09.asm', '5CA6', 'retf 6'),
    ('seg_0AB9_09.asm', '5264', 'ret 6'),
    ('seg_232A_01.asm', '01E0', 'retf 6'),
    ('seg_0AB9_01.asm', '0140', 'ret 4'),
    ('seg_1998_01.asm', '0335', 'retf 4'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_1998_01.asm', '0984', 'retf 4'),
    ('seg_0AB9_20.asm', 'DCFF', 'ret 2'),
    ('seg_0AB9_11.asm', '6CCD', 'ret'),
    ('seg_1998_01.asm', '0818', 'retf 4'),
    ('seg_0AB9_09.asm', '537B', 'ret'),
    ('seg_0AB9_13.asm', '79EC', 'ret'),
]
FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def random_case(rng):
    """(routine, args, regions, rows15, clubs, bank, rets, effects)."""
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    put(0xD0C4, rng.choice([0, 0x0100, 0x0001, 0x0203, rng.randrange(0x0A0A)]), 2)
    put(0xD0AC, rng.choice([0xF, 0, 5]))
    put(0xD0B2, rng.choice([1, 2, 3, 0x20]), 2)
    put(0xD0AE, rng.choice([0, 5, 10, 7, 0x5B]), 2)
    put(0xD6DD, rng.choice([0, 1]))
    put(0xD6E4, rng.choice([2, 3, 5]), 2)
    put(0xD6E6, rng.choice([2, 3, 5]), 2)
    put(0x0D29, rng.randrange(256))
    put(0x0D00, rng.choice([3, 4, 6]))
    put(0x0D01, rng.choice([3, 4, 6]))
    put(0x0CFE, rng.randrange(256))
    put(0x0CFF, rng.randrange(256))
    put(0x0D56, rng.randrange(0, 12))
    put(0x0D57, rng.randrange(0, 12))
    for k in range(30):
        put(0x0CDF + k, rng.randrange(0, 30))
    for k in range(23):
        put(0xCCEF + 25 * k + 0xE, rng.randrange(0, 40), 2)
    for a in (0xDD58, 0xDD5A, 0xDD60, 0xDD62):
        put(a, rng.randrange(65536), 2)
    rows15 = bytes(rng.choice([0, 1, 2, 5, 0xFF, 0x80]) for _ in range(0x400))
    clubs = bytes(rng.randrange(256) for _ in range(0x400))
    bank = bytes([rng.randrange(256)] + [0] * 15)
    rets = {'076D': [rng.choice([0x20, 1, 2, 3, rng.randrange(0, 30)]) for _ in range(400)], '4F89': [rng.choice([0, 0, 1]) for _ in range(40)],
            '5C6E': [rng.choice([0, 1, 0x100, 0x1FF, 5]) for _ in range(5)], '1CA1': [rng.choice([0, 1]) for _ in range(30)]}
    put(0xD086, rng.randrange(0, 5))
    put(0xD087, rng.randrange(0, 5))
    effects = rng.choice([{'50EB': [[(0xD086, rng.randrange(0, 5)), (0xD087, rng.randrange(0, 5))], [(0xD086, rng.randrange(0, 5))]]}, {'50EB': [[(0xD087, rng.randrange(0, 5))], []]}, {}])
    return 'DD02', [], {lo: bytes(raw) for lo, raw in regions.items()}, rows15, clubs, bank, rets, effects


SCENE = []


def machine(name, args, regions, rows15, clubs, bank, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows15, clubs, bank, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or not want['balanced']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the 15-byte rows, the calls to the routines outside the batch with their words, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, rows15, clubs, bank, rets, effects in cases:
        want = machine(name, args, regions, rows15, clubs, bank, rets, effects)
        try:
            got = model.rule(args, regions, rows15, clubs, bank, rets, effects)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
BANK = bytes([7] + [0] * 15)


def clubwords(words):
    """The club rows: the word at each offset {offset: value}."""
    raw = bytearray(0x400)
    for k, v in words.items():
        raw[k], raw[k + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def W(b=None, w=None):
    """The data windows: the clubs 2 and 3 of the sides (D6E4, D6E6), the minute of the clock D0B2 = 20, the player table DS:0CDF + k = k, the order bytes D56 / D57 = 4 / 6."""
    return state({**{0x0D56: 4, 0x0D57: 6, 0x0D00: 90, 0x0D01: 90}, **{0x0CDF + k: k for k in range(30)}, **(b or {})}, {**{0xD6E4: 2, 0xD6E6: 3, 0xD0B2: 20}, **(w or {})})


CLUBS = clubwords({62 * c - 0x40 + 2 * p: 100 * c + p for c in (2, 3) for p in range(30)})      # the player ids of the clubs: 100 club + position


def N(claim, regions=None, rows15=bytes(0x400), clubs=CLUBS, bank=BANK, rets=None, effects=None):
    return (claim, 'DD02', [], W() if regions is None else regions, rows15, clubs, bank, {**(rets or {})}, {**(effects or {})})


def goals(home, away):
    """The targets the call of `50EB` leaves: DS:D086 and D087."""
    return {'50EB': [[(0xD086, home), (0xD087, away)], []]}


NAMED = [   # (claim, routine, args, regions, rows15, clubs, bank, rets, effects)
    N('DD02: no goal needed (targets 0): the copy 0A12, the 22-byte frame fill 0222, 50EB twice, D983, then the tail for the 22 records: 6B2F and 78B7'),
    N('DD02: the home side needs 1 goal and the minute 20 is drawn: 5C6E, then 5083(side word, actor, minute), the frame flag set: 045C(0, 1), 52B6, 78B7', regions=W(b={0xD0C4: 0}),
      rets={'076D': [20, 7, 3], '4F89': [0], '5C6E': [5]}, effects=goals(1, 0)),
    N('DD02: the minute drawn is not the clock\'s: no goal', rets={'076D': [19]}, effects=goals(1, 0)),
    N('DD02: the away side needs 1 goal (target D087): the player is drawn for the other club', rets={'076D': [20, 4, 9], '4F89': [0], '5C6E': [0]}, effects=goals(0, 1)),
    N('DD02: 4F89 refuses the first player: another is drawn (076D(30) again)', rets={'076D': [20, 4, 5, 6], '4F89': [1, 0], '5C6E': [0]}, effects=goals(1, 0)),
    N('DD02: a side with 15 goals (0xF) scores no more', regions=W(w={0xD0C4: 0x000F}), rets={'076D': [20] * 20}, effects=goals(16, 0)),
    N('DD02: the counters of the word D0C4 are swapped on entry and back at the end (home in the high byte)', regions=W(w={0xD0C4: 0x0203}), effects=goals(3, 4)),
    N('DD02: the targets are cut by the goals already scored (D086 - 2)', regions=W(w={0xD0C4: 0x0200}), rets={'076D': [20, 20, 3], '4F89': [0], '5C6E': [1]}, effects=goals(4, 0)),
    N('DD02: D0AC = 0xF takes the draw bound from DS:0D01 and D983 the byte 0CFF', regions=W(b={0xD0AC: 0xF, 0x0D00: 50, 0x0D01: 60, 0x0CFE: 8, 0x0CFF: 9}), effects=goals(1, 0), rets={'076D': [20, 4, 9]}),
    N('DD02: the sent-off sum: the high byte of D56 + the answer of 5C6E stays in the word pushed first to 5083', rets={'076D': [20, 4, 9], '4F89': [0], '5C6E': [0x1FF]}, effects=goals(1, 0)),
    N('DD02: with the tail: a record 1CA1 true calls 093F; false with D0AE % 5 = 0 lowers the row byte +8 (above 1)', regions=W(w={0xD0AE: 10}), rows15=bytes([0, 0, 0, 0, 0, 0, 0, 0, 5] * 120), rets={'1CA1': [1, 0, 1, 0] * 6}),
    N('DD02: D0AE not a multiple of 5 leaves the rows', regions=W(w={0xD0AE: 11}), rows15=bytes([0, 0, 0, 0, 0, 0, 0, 0, 5] * 120)),
    N('DD02: with D6DD set and no goal scored: DBC6(frame) is called; with a goal it is not', regions=W(b={0xD6DD: 1})),
]


def B(regions=None, rows15=bytes(0x400), clubs=CLUBS, bank=BANK, rets=None, effects=None):
    return N('b', regions, rows15, clubs, bank, rets, effects)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for target in (0, 1, 2, 3):
        for counters in (0x0000, 0x0100, 0x0001, 0x0101, 0x020F):
            for minute in (19, 20, 21):
                cases.append(B(regions=W(w={0xD0C4: counters, 0xD0B2: minute}), rets={'076D': [20] * 5 + [4, 9], '4F89': [0], '5C6E': [0]}, effects=goals(target, target)))
    for count in (0xD, 0xE, 0xF, 0x10):
        for side in (0, 1):
            for minute in (19, 20):
                cases.append(B(regions=W(w={0xD0C4: count << (8 if side == 0 else 0), 0xD0B2: minute}), rets={'076D': [20] * 8, '4F89': [0], '5C6E': [0]},
                               effects=goals(16, 0) if side == 0 else goals(0, 16)))
    for d0ae in (0, 1, 4, 5, 6, 10, 0x5B):
        for row in (0, 1, 2, 0x80, 0xFF):
            cases.append(B(regions=W(w={0xD0AE: d0ae}), rows15=bytes([0, 0, 0, 0, 0, 0, 0, 0, row] * 120), rets={'1CA1': [0, 1] * 12}))
    for d6dd in (0, 1):
        for goal in (0, 1):
            cases.append(B(regions=W(b={0xD6DD: d6dd}), rets={'076D': [20, 4], '4F89': [0], '5C6E': [0]}, effects=goals(goal, 0)))
    for reply in (0, 1, 0x100, 0x101):
        cases.append(B(rets={'076D': [20, 4, 5, 6], '4F89': [reply, 0], '5C6E': [0]}, effects=goals(1, 0)))
    for sent in (0, 0xFF, 0x100, 0x1FF, 0xFFFF):
        cases.append(B(rets={'076D': [20, 4], '4F89': [0], '5C6E': [sent]}, effects=goals(0, 1)))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, rows15, clubs, bank, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, rows15, clubs, bank, rets, effects)
        got = model.rule(args, regions, rows15, clubs, bank, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows15, clubs, bank, rets, effects in NAMED:
        out = machine(name, args, regions, rows15, clubs, bank, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T334', 'what': 'the effects of the routine 0AB9:DD02 run as machine code from the listing bytes (the calls to the stubbed routines with the words they pop, digests of the 15-byte rows and the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T334 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
