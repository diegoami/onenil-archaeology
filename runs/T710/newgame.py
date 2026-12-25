#!/usr/bin/env python3
"""T710: the division-name ids (45 ... 156) across the four league files of One-Nil 96: how many hold the same byte in all four, and how the ids 45 ... 156 divide
into a length, a character of a name and 0 past it. Counts and ids only.   python3 runs/T710/newgame.py   writes runs/T710/names-r0001.json"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = ('ENGL-94', 'ENGL-95', 'ITAL-94', 'SCOT-94')


def main():
    path = HERE / 'names-r0001.json'
    assert not path.exists(), 'records are never overwritten (rule 13)'
    blocks = {f: (ROOT / f'.cache/One-Nil96/{f}.DAT').read_bytes()[6:6 + 112] for f in FILES}
    same, kinds = [], {}
    for ident in range(45, 157):
        at = ident - 45
        values = [blocks[f][at] for f in FILES]
        if len(set(values)) == 1:
            same.append(ident)
        kinds[ident] = ['length' if at % 16 == 0 else 'character' if at % 16 <= blocks[f][at - at % 16] else 'past the name' for f in FILES]
    record = {'task': 'T710', 'files': list(FILES), 'ids': [45, 156], 'same_in_all_four': same,
              'past_the_name_in_all_four_and_zero': [i for i in range(45, 157) if set(kinds[i]) == {'past the name'} and all(blocks[f][i - 45] == 0 for f in FILES)]}
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    z = record['past_the_name_in_all_four_and_zero']
    print(len(same), len(z), 'same ids <=176:', same[:80], '\nzero past all:', z)
    print('characters in every file', sum(1 for i in kinds if set(kinds[i]) == {'character'}))


if __name__ == '__main__':
    main()
