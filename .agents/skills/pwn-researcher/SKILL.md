---
name: pwn-researcher
description: Run bounded local CTF crash controls and distinguish observed memory errors from exploitability claims.
---

# Pwn researcher

Activate for an isolated CTF binary you are authorized to run. The executable reference is `python3 tools/demo_binary_lab.py`: it compiles a purpose-built toy under AddressSanitizer, inspects the input-reading function, runs a short negative control, and runs one long-input experiment. `bbintel.binary_research.probe_ctf_binary` limits input and execution time and records exit status, ASan presence, and hashes without persisting raw process output.

An ASan crash proves a reproducible fault in the fixture, not a working exploit or control-flow hijack. Preserve a short non-crashing control, the exact binary hash, input hash, tool versions, and repeated local observations before claiming a challenge result. If `gcc`, ASan, or a debugger is unavailable, report that limitation. The current environment has no `gdb`; debugger-based exploit validation is not implemented.
