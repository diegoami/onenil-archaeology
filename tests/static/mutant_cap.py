"""The address-space cap of one mutant in the mutation tests (the #733 pattern, bounded by the free memory: T559, F554)."""
import resource


def _field(path, name):
    """the value in bytes of a `Name:  123 kB` line of a /proc file, or 0"""
    with open(path) as lines:
        for line in lines:
            if line.startswith(name + ':'):
                return int(line.split()[1]) * 1024
    return 0


def mutant_cap(old_limit):
    """What the process already maps plus 6 GiB, or half the memory the machine has free if that is less (the address space of the process is far above its resident memory: a fixed
    headroom above VmSize could let a runaway mutant exhaust the machine), never above the limits already set."""
    size = _field('/proc/self/status', 'VmSize')
    available = _field('/proc/meminfo', 'MemAvailable')
    cap = size + (min(6 << 30, available // 2) if available else 6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap
