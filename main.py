#!/usr/bin/env python3
"""Copy entry.txt to the make.fun output directory."""

import os
from pathlib import Path


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / "entry.txt"
    text = source.read_text(encoding="utf-8") if source.exists() else ""

    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    candidates = []
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path("/output"))
    candidates.append(script_dir)

    for out_dir in candidates:
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / "entry.txt").write_text(text, encoding="utf-8")
            return
        except OSError:
            continue


if __name__ == "__main__":
    main()
