# T704: the command server inside a stopped run (run.py execs `<private>/go.py` once a stop, in the process that holds the game and its remembered bars).
# Each cmd-N.py not yet done is run here, until one finishes the week and sets `resume`.
import sys, time, traceback
main_frame = sys._getframe(1)
ns = dict(main_frame.f_globals)
ns.update(main_frame.f_locals)
ns.update(main_frame=main_frame, resume=False)
n = 0
print('command server ready', flush=True)
while not ns['resume']:
    n += 1
    path = private / f'cmd-{n}.py'
    if (private / f'cmd-{n}.done').exists():
        continue
    while not path.exists():
        time.sleep(5)
    try:
        exec(compile(path.read_text(), str(path), 'exec'), ns)
    except BaseException:
        traceback.print_exc()
    (private / f'cmd-{n}.done').write_text('')
    print('cmd', n, 'done', flush=True)
