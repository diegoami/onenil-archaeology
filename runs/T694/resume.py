"""T694: a snapshot every 15 minutes (runs/T478/snapshot.py) so that a run cut off by a restart of the container goes on. `screen_keys` is a bound method and is taken
off while the snapshot is written."""
import snapshot


class Periodic(snapshot.Snapshots):
    def write(self):
        week = self.o.w
        kept = week.__dict__.pop('screen_keys', None)
        try:
            super().write()
        finally:
            if kept is not None:
                week.screen_keys = kept


def play(o, path, selections, start, state):
    """`snapshot.play_on` with a snapshot of the run and of `state()` at `path` every 900 s; the file is removed when the week ends."""
    taken = Periodic(o, path, state, every=900)
    try:
        out = snapshot.play_on(o, selections, start)
    finally:
        o.g.mu = taken.uc
    path.unlink(missing_ok=True)
    return out
