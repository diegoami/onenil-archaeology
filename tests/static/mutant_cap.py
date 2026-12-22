"""The address-space cap of one mutant in the mutation tests (the #733 pattern, bounded by the free memory: T559, F554)."""
import resource

HEADROOM = 2 << 30      # room for one more emulator (about 1 GiB of address space each) and the model's own data; a runaway mutant stops here


def _field(path, name):
    """the value in bytes of a `Name:  123 kB` line of a /proc file, or 0"""
    with open(path) as lines:
        for line in lines:
            if line.startswith(name + ':'):
                return int(line.split()[1]) * 1024
    return 0


def mutant_cap(old_limit):
    """What the process already maps plus 2 GiB, or half the memory the machine has free if that is less (the address space of the process is far above its resident memory: a fixed
    headroom above VmSize could let a runaway mutant exhaust the machine), never above the limits already set."""
    size = _field('/proc/self/status', 'VmSize')
    available = _field('/proc/meminfo', 'MemAvailable')
    cap = size + (min(HEADROOM, available // 2) if available else HEADROOM)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap
