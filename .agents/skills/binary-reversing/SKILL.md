---
name: binary-reversing
description: Inspect a local CTF ELF, reconstruct named functions and call targets, and record reproducible observations.
---

# Binary reversing

Activate for a user-authorized local CTF ELF. Run `python3 tools/demo_binary_lab.py` for the isolated reference workflow, or import `bbintel.binary_research.inspect_elf` and `inspect_function` for an owned challenge binary. These functions invoke installed `readelf`, `nm`, and `objdump`; missing tools are setup failures. Record the binary hash, ELF class, machine, available symbols, selected function, and call targets. Treat call targets as leads, not vulnerability proof. A stripped binary requires another tool path; this skill does not claim function recovery from stripped code.

Do not execute an unknown binary merely to inspect it. Keep source, challenge inputs, and private competition material outside tracked reports. If symbols or disassembly are unavailable, record the missing observation and stop that line of reasoning.
