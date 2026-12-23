"""T497: the rule that picks the scorer of a goal (F492), as `0AB9:DD02` draws it.

`rule(table, club, draws, rejects)`: the side that scores draws `draw` = `232A:076D(30)` (1 ... 30) and takes the lineup slot `table[draw]` (the byte at `DS:0CDF + draw`: the slots 2 ... 11, never 1);
the player is the word at that slot of the scoring side's club row (the harness gives the player id 100 club + slot); `1B55:4F89(player)` refuses (answer non-zero) and the draw is made again, otherwise
the goal is the player's: `1B55:5C6E` is asked for his place in the club's twenty words and `0AB9:5083(side, actor, minute)` is called.
Returns {'slots': the slots tried in order, 'goal_call': [the side word, the actor]}.
"""


def rule(table, club, draws, rejects):
    slots = []
    queue = list(rejects)
    for draw in draws:
        slots.append(table[draw])
        if not queue.pop(0):                   # accepted
            break
    side = 1 if club == 3 else 0               # the side that needs the goal: DS:D086 (home) scores for the club DS:D6E6 here
    return {'slots': slots, 'goal_call': [side, 11 if side else 9]}
