#!/usr/bin/env python3
"""Local shop-lab HTTP server. Bind to 127.0.0.1 only."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bbintel.lab import LAB_HOST, LabServer, reset_state


def main() -> None:
    parser = argparse.ArgumentParser(description="Intentionally vulnerable local lab")
    parser.add_argument("--host", default=LAB_HOST)
    parser.add_argument("--port", type=int, default=8471)
    args = parser.parse_args()
    if args.host not in {"127.0.0.1", "localhost"}:
        parser.error("lab_server binds only to 127.0.0.1 or localhost")
    reset_state()
    server = LabServer(args.host, args.port)
    print("shop-lab listening on", server.base_url)
    print("Actors: Bearer token-a (user 1, order 101), Bearer token-b (user 2, order 202)")
    try:
        server.httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopping")
        server.stop()


if __name__ == "__main__":
    main()
