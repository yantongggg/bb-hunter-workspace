#!/usr/bin/env python3
"""Build and inspect a purpose-built local CTF crash fixture."""
import json
import subprocess
import tempfile
from pathlib import Path

from bbintel.binary_research import inspect_elf, inspect_function, probe_ctf_binary


SOURCE = r'''#include <stdio.h>
int read_note(void) {
    char note[16];
    if (!fgets(note, 128, stdin)) return 1;
    puts("note received");
    return 0;
}
int main(void) { return read_note(); }
'''


def main():
    with tempfile.TemporaryDirectory(prefix="bb-binary-lab-") as tmp:
        source, binary = Path(tmp) / "toy.c", Path(tmp) / "toy"
        source.write_text(SOURCE)
        subprocess.run(["gcc", "-O0", "-g", "-fsanitize=address", "-fno-omit-frame-pointer",
                        str(source), "-o", str(binary)], check=True, capture_output=True)
        metadata = inspect_elf(binary)
        function = inspect_function(binary, "read_note")
        control = probe_ctf_binary(binary, b"hello\n")
        long_input = probe_ctf_binary(binary, b"A" * 80 + b"\n")
        print(json.dumps({"elf_class": metadata["elf_class"], "machine": metadata["machine"],
            "function_found": "read_note" in metadata["functions"],
            "read_note_calls": function["call_targets"],
            "control_crashed": control["crashed"], "long_input_crashed": long_input["crashed"],
            "long_input_asan_observed": long_input["asan_observed"],
            "binary_sha256": metadata["sha256"]}, indent=2))


if __name__ == "__main__":
    main()
