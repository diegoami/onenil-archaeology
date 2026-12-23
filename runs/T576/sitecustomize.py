"""T576: the tracer: put this directory on PYTHONPATH with T576_TRACE=<file>, and every 16-bit x86 Unicorn machine writes, once each, every instruction it reaches
(`machine cs address bytes`). The hook is registered when the machine is made, so before any hook of the checker: a callee the checker stubs at its entry shows one instruction."""
import os

TRACE = os.environ.get('T576_TRACE')
if TRACE:
    try:
        from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_16
        from unicorn.unicorn_py3.unicorn import Uc
        from unicorn.x86_const import UC_X86_REG_CS
    except ImportError:
        Uc = None
    if Uc is not None:
        _init, _count = Uc.__init__, [0]

        def _traced(self, arch, mode, *args, **kwargs):
            _init(self, arch, mode, *args, **kwargs)
            if arch != UC_ARCH_X86 or not mode & UC_MODE_16:
                return
            _count[0] += 1
            name, seen = f'{os.getpid()}.{_count[0]}', set()

            def hook(uc, address, size, _):
                if address not in seen:
                    seen.add(address)
                    if size <= 16:
                        with open(TRACE, 'a') as out:
                            out.write(f'{name} {uc.reg_read(UC_X86_REG_CS):04X} {address:X} {bytes(uc.mem_read(address, size)).hex()}\n')

            self.hook_add(UC_HOOK_CODE, hook)

        Uc.__init__ = _traced
