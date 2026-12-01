#!/usr/bin/env python3
"""Remove the built-in SELinux-hide implementation from a pinned KernelPatch tree."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
patch = root / "kernel/patch"

def replace_once(path: Path, old: str, new: str) -> None:
    data = path.read_text()
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one patch target in {path}, found {count}")
    path.write_text(data.replace(old, new, 1))

# Remove the boot-time SELinux policy snapshot hook. This subsystem exists only
# to support the built-in SELinux-hide implementation; Android's normal
# sepolicy flag fix and KernelPatch's core SELinux bypass remain untouched.
p = patch / "patch.c"
replace_once(
    p,
    "/* Capture SELinux policy loads from the boot path: the platform policy is\n"
    " * loaded by init long before post-fs-data, so the hook must be in place now. */\n"
    "int selinux_sepolicy_boot_init();\n",
    "",
)
replace_once(
    p,
    '    log_boot("selinux_sepolicy_boot_init: %d\\n", selinux_sepolicy_boot_init());\n',
    "",
)
replace_once(p, "// int selinux_hide_init();\n", "")

# Remove feature-specific post-fs-data handling, but preserve package config,
# sucompat initialization, safe-mode handling, and AP KPM loading verbatim.
p = patch / "common/user_event.c"
replace_once(p, "#include <selinux_hide.h>\n", "")
replace_once(
    p,
    "        // selinux_hide is driven by the post-fs-data before/after events in\n"
    "        // place of the SELinux policy-load phase\n\n"
    "    }\n"
    '    if (lib_strcmp(safe_event, "post-fs-data") == 0){\n'
    "        selinux_hide_post_fs_data(safe_args);\n"
    "    }\n",
    "    }\n",
)

# Remove the feature's supercall control endpoint without touching sucompat's
# other feature controls or the standard root/supercall implementation.
p = patch / "common/sucompat.c"
replace_once(p, "#include <selinux_hide.h>\n", "")
replace_once(
    p,
    '    if (!strcmp(name, "selinux_hide")) {\n'
    "        return selinux_hide_control(state);\n"
    "    }\n\n",
    "",
)

for rel in (
    "common/selinux_hide.c",
    "common/selinux_sepolicy.c",
    "include/selinux_hide.h",
    "include/selinux_sepolicy.h",
):
    target = patch / rel
    if not target.is_file():
        raise SystemExit(f"Expected KernelPatch feature file missing: {target}")
    target.unlink()

# Fail closed: neither feature name nor its policy-snapshot subsystem may
# remain in the KernelPatch source that is about to be compiled into kpimg.
forbidden = ("selinux_hide", "selinux_sepolicy", "lookup_name_with_suffix")
remaining = []
for file in (root / "kernel").rglob("*"):
    if not file.is_file() or file.suffix not in {".c", ".h", ".S", ".s", ".lds", ".mk"} and file.name != "Makefile":
        continue
    try:
        content = file.read_text()
    except (UnicodeDecodeError, OSError):
        continue
    for token in forbidden:
        if token in content:
            remaining.append(f"{file.relative_to(root)}: {token}")
if remaining:
    raise SystemExit("SELinux-hide code references remain:\n" + "\n".join(remaining))

# Guard the critical KPM path that must remain intact.
user_event = (root / "kernel/patch/common/user_event.c").read_text()
if "load_ap_kpm_modules();" not in user_event or "extra_event_init_args(safe_event, safe_args);" not in user_event:
    raise SystemExit("KPM loading/event dispatch was unexpectedly changed")

print("KernelPatch SELinux-hide implementation and policy snapshot removed; KPM path verified.")
