"""T163/T166: declared first-eligible-remaining team inputs through the original UI.

The original, not this module, changes the team. Keys enter through Guest.press/run. Eligibility is
1B55:4F89: an occupied id, signed player15+8 at least 1, and no 0xA6 bit in player15+11.
V1 refuses an empty XI; v2 additionally fills its first empty starter.
"""
import hashlib

POLICY = "first-eligible-remaining-v1"
POLICY_V2 = "first-eligible-remaining-v2"
CANT_PLAY = 0xA6
R28 = 90186                         # save.py: 176 club records of 62 bytes
R32 = 144042                        # the game state's save offset
BLOCK = "[DS:D7C2]"


class ChoiceError(ValueError):
    """The declared rule has no legal choice (or the UI did not follow it)."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def signed(value):
    return value - 256 if value > 127 else value


def reasons(fitness, status):
    """4F89's non-id reasons for a player record's two relevant bytes."""
    out = [f"fitness {signed(fitness)}"] if signed(fitness) < 1 else []
    return out + [name for bit, name in ((8, "suspended"), (6, "sent off"),
                                         (2, "international duty"), (3, "substituted"))
                  if status & (1 << (bit - 1))]


def eligible(player):
    return player != 0 and not player["reasons"]


def choose(roster, players, fill_empty=False):
    """The declared outgoing/incoming slots; v2 also admits an empty outgoing starter."""
    for outgoing in range(11):
        pid = roster[outgoing]
        if pid and not eligible(players[pid]):
            for incoming in range(11, 20):
                candidate = roster[incoming]
                if candidate and eligible(players[candidate]):
                    return outgoing, incoming
            raise ChoiceError("no eligible player remains in slots 11-19")
    if fill_empty:
        for outgoing in range(11):
            if not roster[outgoing]:
                for incoming in range(11, 20):
                    candidate = roster[incoming]
                    if candidate and eligible(players[candidate]):
                        return outgoing, incoming
                raise ChoiceError("no eligible player remains in slots 11-19 for an empty starter")
    raise ChoiceError("no occupied ineligible starter; an empty XI is a different refusal")


def plan(roster, players, fill_empty=False):
    """The rule's choices without the original's reorder (also the UI preflight)."""
    roster = list(roster)
    out = []
    while True:
        try:
            a, b = choose(roster, players, fill_empty=fill_empty)
        except ChoiceError as error:
            if str(error).startswith("no eligible"):
                raise
            return out
        out.append((a, b, roster[a], roster[b]))
        roster[a], roster[b] = roster[b], roster[a]


def selected(g):
    """The squad loop's one-based selected player row (0AB9:CBF0/C3C6)."""
    row = g.rd(0x037E, 1)
    if not 1 <= row <= 20:
        raise ChoiceError(f"the original's selected row is outside 1-20: {row}")
    return row


def roster(g, club):
    address = g.far(0xD7C2) + (club - 1) * 62
    return [g.word_at(address + 2 * slot) for slot in range(20)]


def player_values(g, ids):
    out = {}
    for pid in sorted(set(ids)):
        if pid:
            record = g.far(0xD7BE) + 15 * pid
            fitness, status = g.mem(record + 8, 1)[0], g.mem(record + 11, 1)[0]
            out[pid] = {"fitness": signed(fitness), "status": status,
                        "reasons": reasons(fitness, status)}
    return out


def differing_blocks(before, after):
    import save
    out, offset = [], 0
    for name, size in save.BLOCKS:
        if before[offset:offset + size] != after[offset:offset + size]:
            out.append(name)
        offset += size
    return out


def verify_images(before, after, club, before_roster, after_roster):
    """Only team selection may differ: this club's 20 words and its recomputed +0x32 count."""
    blocks = differing_blocks(before, after)
    player_block = "[DS:D7BA]"
    if blocks not in ([BLOCK], [player_block, BLOCK]):
        details = []
        if player_block in blocks:
            for player in range(3921):
                for byte in range(8):
                    at = 3 + 8 * player + byte
                    if before[at] != after[at]:
                        details.append(f"player {player} +{byte}: {before[at]}->{after[at]}")
        raise ChoiceError(f"team selection changed unrelated save blocks: {blocks}; "
                          f"player changes: {details[:40]}")
    if player_block in blocks:
        changed = [at for at in range(3, 3 + 3921 * 8) if before[at] != after[at]]
        # 1B55:7777 normalises the empty id-0 record's current-position sentinel.
        # This is not a player record; no actual player's byte may change.
        if changed != [3 + 6] or before[3 + 6] != 0 or after[3 + 6] != 14:
            raise ChoiceError(f"team selection changed real player bytes or a wrong sentinel: {changed[:40]}")
    offset = R28
    for other in range(176):
        a = before[offset + 62 * other:offset + 62 * (other + 1)]
        b = after[offset + 62 * other:offset + 62 * (other + 1)]
        if other + 1 != club and a != b:
            raise ChoiceError(f"team selection changed club {other + 1}")
        if other + 1 == club:
            changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
            if any(i >= 40 and i != 0x32 for i in changed):
                raise ChoiceError(f"team selection changed club record bytes outside roster/+0x32: {changed}")
    if sorted(before_roster) != sorted(after_roster):
        raise ChoiceError("the original's team selection did not preserve the twenty roster ids")


def repair(oracle, refusal):
    """Consume Week's queued Space and apply the selected declared policy through the original UI."""
    policy = oracle.team_policy
    if policy not in (POLICY, POLICY_V2):
        raise ChoiceError("no declared team-selection policy")
    fill_empty = policy == POLICY_V2
    g, week = oracle.g, oracle.w
    manager = g.mem(g.far(0xD7D2) + 4, 1)[0]
    if manager not in (1, 2):
        raise ChoiceError(f"no active human manager: {manager}")
    club = g.rd(0xDCBA + manager - 1, 1)
    if not club:
        raise ChoiceError("the active manager has no club")
    before = oracle.image()
    before_roster = roster(g, club)
    players = player_values(g, before_roster)
    planned = plan(before_roster, players, fill_empty=fill_empty)  # preflight before touching the UI
    receipt = {"rule": policy, "manager": manager, "club": club, "refusal": refusal,
               "before_sha256": sha(before), "roster_before": before_roster,
               "players": {str(k): v for k, v in players.items()}, "planned_choices": len(planned),
               "keys": [], "choices": [], "rosters": [], "draws_before": week.draws,
               "files_before": {name: sha(data) for name, data in g.files.items()},
               "unsupported_before": len(g.unsupported), "keys_delivered_before": len(g.keys_delivered)}

    def run(key, note):
        if not g.run(max_steps=400_000_000):
            raise ChoiceError(f"no UI key wait during {note}")
        screen = g.screen()
        step = {"key": key, "note": note, "screen_sha256": screen.digest()}
        try:
            step["selected_row"] = selected(g)
        except ChoiceError:
            step["selected_row"] = None
        receipt["keys"].append(step)
        return screen.text()

    text = run(None, "consume Week's already-queued Space")
    if "PLAY GAME" not in text or "Change tactics" not in text or \
            "ineligible player" in text or "insufficient players" in text:
        raise ChoiceError("the queued Space did not return to match preparation")
    g.press("space")
    text = run("space", "open Players from preparation")
    if "FIRST TEAM" not in text or "SUBS" not in text:
        raise ChoiceError("Space did not open the pre-match Players screen")
    receipt["roster_on_entry"] = roster(g, club)
    receipt["rosters"].append(receipt["roster_on_entry"])

    def go(slot, note):
        while selected(g) != slot + 1:
            row = selected(g)
            key = "Down" if row < slot + 1 else "Up"
            g.press(key)
            run(key, note)
            expected = row + (1 if key == "Down" else -1)
            if selected(g) != expected:
                raise ChoiceError(f"{key} moved the original's row {row} to {selected(g)}, not {expected}")

    for number in range(1, 12):
        current = roster(g, club)
        values = player_values(g, current)
        try:
            outgoing, incoming = choose(current, values, fill_empty=fill_empty)
        except ChoiceError as error:
            if str(error).startswith("no eligible"):
                raise
            break
        out_id, in_id = current[outgoing], current[incoming]
        # The original rejects Return on an empty source. For a v2 fill, pick the
        # occupied eligible bench player and place him into the empty starter.
        source, destination = (incoming, outgoing) if not out_id else (outgoing, incoming)
        source_note = "select first eligible remaining player" if not out_id else "select ineligible starter"
        destination_note = "place into the empty starter" if not out_id else \
                           "select first eligible remaining player"
        go(source, source_note)
        g.press("Return")
        text = run("Return", "pick the declared source")
        if "PUT HERE" not in text or selected(g) != source + 1:
            raise ChoiceError("Return did not begin PUT HERE at the declared source")
        go(destination, destination_note)
        g.press("Return")
        text = run("Return", "place at the declared destination")
        if "PUT HERE" in text:
            raise ChoiceError("Return did not complete the declared exchange")
        after = roster(g, club)
        receipt["choices"].append({"number": number, "outgoing_slot": outgoing, "incoming_slot": incoming,
                                   "outgoing_player": out_id, "incoming_player": in_id,
                                   "roster_after": after})
        receipt["rosters"].append(after)

    after_roster = roster(g, club)
    values = player_values(g, after_roster)
    if any(not pid or not eligible(values[pid]) for pid in after_roster[:11]):
        raise ChoiceError("the repaired first eleven is not occupied and eligible")
    g.press("Escape")
    text = run("Escape", "return to preparation")
    if "PLAY GAME" not in text or "Change tactics" not in text:
        raise ChoiceError("Escape did not return to match preparation")
    after = oracle.image()
    receipt.update({
        "after_sha256": sha(after), "roster_after": after_roster,
        "final_first_eleven": after_roster[:11], "differing_blocks": differing_blocks(before, after),
        "empty_player_sentinel": ({"before": before[3 + 6], "after": after[3 + 6]}
                                  if "[DS:D7BA]" in differing_blocks(before, after) else None),
        "draws_delta": week.draws - receipt["draws_before"],
        "files_unchanged": receipt["files_before"] == {name: sha(data) for name, data in g.files.items()},
        "unsupported_delta": len(g.unsupported) - receipt["unsupported_before"],
        "keys_delivered": g.keys_delivered[receipt.pop("keys_delivered_before"):],
        "preparation_sha256": receipt["keys"][-1]["screen_sha256"],
    })
    verify_images(before, after, club, before_roster, after_roster)
    if receipt["draws_delta"] or not receipt["files_unchanged"] or receipt["unsupported_delta"]:
        raise ChoiceError("the team UI consumed draws, wrote files or used an unsupported service")
    if len(receipt["choices"]) != len(planned):
        raise ChoiceError("the original's reordered choices diverged from the declared preflight count")
    return receipt
