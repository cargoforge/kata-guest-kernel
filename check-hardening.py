#!/usr/bin/env python3
"""Check a built guest kernel's .config against CargoForge's hardening
fragments and a KSPP-based list of settings that matter for a Kata guest.

    python3 check-hardening.py <kernel .config> <fragment.conf> [...]

Fails (exit 1) when a line a fragment asks for didn't make it into the
config (Kconfig silently drops an option whose dependencies aren't met), or
when an option the "must" list below needs is wrong. The "report" list is
printed for information only. Needs nothing but Python 3.
"""

import re
import sys

LINE = re.compile(r"^(?:CONFIG_(\w+)=(.*)|# CONFIG_(\w+) is not set)$")

# What every CargoForge guest kernel must have (tier 1 plus Kata's own
# security baseline). An option name maps to the accepted values; "n" means
# unset.
MUST = {
    "STACKPROTECTOR_STRONG": {"y"},
    "STRICT_KERNEL_RWX": {"y"},
    "VMAP_STACK": {"y"},
    "RANDOMIZE_BASE": {"y"},
    "RANDOMIZE_MEMORY": {"y"},
    "RANDOMIZE_KSTACK_OFFSET_DEFAULT": {"y"},
    "HARDENED_USERCOPY": {"y"},
    "FORTIFY_SOURCE": {"y"},
    "INIT_ON_ALLOC_DEFAULT_ON": {"y"},
    "INIT_STACK_ALL_ZERO": {"y"},
    "SLAB_FREELIST_RANDOM": {"y"},
    "SLAB_FREELIST_HARDENED": {"y"},
    "SLAB_BUCKETS": {"y"},
    "SLAB_MERGE_DEFAULT": {"n"},
    "LIST_HARDENED": {"y"},
    "BUG_ON_DATA_CORRUPTION": {"y"},
    "SCHED_STACK_END_CHECK": {"y"},
    "SECCOMP_FILTER": {"y"},
    "SECURITY_LANDLOCK": {"y"},
    "SECURITY_LOCKDOWN_LSM": {"y"},
    "SECURITY_DMESG_RESTRICT": {"y"},
    "BPF_UNPRIV_DEFAULT_OFF": {"y"},
    "DEFAULT_MMAP_MIN_ADDR": {"65536"},
    "LEGACY_VSYSCALL_NONE": {"y"},
    "MODIFY_LDT_SYSCALL": {"n"},
    "IA32_EMULATION": {"n"},
    "X86_X32_ABI": {"n"},
    "MODULES": {"n"},
    "KEXEC": {"n"},
    "KEXEC_FILE": {"n"},
    "HIBERNATION": {"n"},
    "DEVMEM": {"n"},
    "DEVPORT": {"n"},
    "PROC_KCORE": {"n"},
    "KPROBES": {"n"},
    "FTRACE": {"n"},
    "USERFAULTFD": {"n"},
    "BINFMT_MISC": {"n"},
    "LDISC_AUTOLOAD": {"n"},
    "LEGACY_TIOCSTI": {"n"},
    "MAGIC_SYSRQ": {"n"},
    "VSOCKETS_LOOPBACK": {"n"},
    "MITIGATION_PAGE_TABLE_ISOLATION": {"y"},
    "MITIGATION_RETPOLINE": {"y"},
    "MITIGATION_SLS": {"y"},
    "X86_KERNEL_IBT": {"y"},
}

# Printed for information: tier 2 and later work, and known trade-offs.
REPORT = [
    "INIT_ON_FREE_DEFAULT_ON", "RANDOM_KMALLOC_CACHES", "PANIC_ON_OOPS",
    "UBSAN_BOUNDS", "UBSAN_TRAP", "PAGE_TABLE_CHECK_ENFORCED",
    "STATIC_USERMODEHELPER", "LOCK_DOWN_KERNEL_FORCE_CONFIDENTIALITY",
    "SECURITY_YAMA", "SHUFFLE_PAGE_ALLOCATOR", "BPF_JIT",
    "ZERO_CALL_USED_REGS",
    "KSTACK_ERASE", "CFI_CLANG", "RANDSTRUCT_FULL", "KFENCE",
    "USER_NS", "IO_URING", "NF_TABLES", "PERF_EVENTS", "DEBUG_FS",
    "X86_MSR", "PACKET", "XFRM_USER", "NET_9P", "SECURITY_SELINUX",
    "CMDLINE",
]


def parse(path):
    values = {}
    with open(path) as f:
        for raw in f:
            m = LINE.match(raw.strip())
            if not m:
                continue
            if m.group(1):
                values[m.group(1)] = m.group(2).strip('"')
            else:
                values[m.group(3)] = "n"
    return values


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip())
        return 2
    config = parse(argv[1])
    failures = []

    for frag in argv[2:]:
        for name, want in parse(frag).items():
            have = config.get(name, "n")
            if have != want:
                failures.append(f"{frag}: CONFIG_{name} asked {want!r}, built {have!r}")

    for name, ok in MUST.items():
        have = config.get(name, "n")
        if have not in ok:
            failures.append(f"must: CONFIG_{name} is {have!r}, want {'/'.join(sorted(ok))}")

    print(f"{len(MUST)} required settings checked, {len(failures)} problems")
    for line in failures:
        print("  FAIL", line)
    print("For information:")
    for name in REPORT:
        print(f"  CONFIG_{name}={config.get(name, 'n')}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
