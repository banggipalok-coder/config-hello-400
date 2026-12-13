#!/usr/bin/env python3
"""Validate entry.txt (exactly one physical line) and copy it atomically
to the make.fun output directory.

Output directory selection:
1. $MAKEFUN_OUTPUT_DIR, if set.
2. /output, as a fallback.
The script directory is never used as an output location; if no candidate
directory can be written, the program fails with a clear error.
"""

import os
import sys
import tempfile
from pathlib import Path


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def load_single_line(source: Path) -> str | int:
    """Return the entry text normalised to exactly one trailing newline,
    or an int exit code after printing a clear error."""
    if not source.is_file():
        return fail(f"entry file not found: {source}")
    try:
        raw = source.read_text(encoding="utf-8")
    except OSError as exc:
        return fail(f"cannot read {source}: {exc}")
    except UnicodeDecodeError as exc:
        return fail(f"{source} is not valid UTF-8: {exc}")

    if raw == "":
        return fail(f"{source} is empty; expected exactly one non-empty line")

    # Allow one optional trailing line ending, then require a single line.
    body = raw
    if body.endswith("\r\n"):
        body = body[:-2]
    elif body.endswith(("\n", "\r")):
        body = body[:-1]

    if body.strip() == "":
        return fail(f"{source} is empty; expected exactly one non-empty line")
    if "\n" in body or "\r" in body:
        line_count = len(raw.splitlines())
        return fail(
            f"{source} must contain exactly one physical line, "
            f"found {line_count} lines"
        )

    return body + "\n"


def write_atomically(out_dir: Path, text: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / "entry.txt"
    fd, tmp_name = tempfile.mkstemp(
        dir=out_dir, prefix=".entry-", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        # tempfile.mkstemp creates the file with mode 0600, and os.replace
        # would preserve that. The make.fun grader reads /output as a
        # different user and requires every output file to be mode 0644,
        # so make the temp file world-readable before moving it into place.
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return dest


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    source = script_dir / "entry.txt"

    result = load_single_line(source)
    if isinstance(result, int):
        return result
    text = result

    candidates: list[Path] = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.append(Path("/output"))

    errors: list[str] = []
    for out_dir in candidates:
        try:
            dest = write_atomically(out_dir, text)
        except OSError as exc:
            errors.append(f"{out_dir}: {exc}")
            continue
        line_chars = len(text) - 1  # exclude the single trailing newline
        total_bytes = len(text.encode("utf-8"))
        print(
            f"Wrote {line_chars} characters (1 line, "
            f"{total_bytes} bytes incl. newline) to {dest}"
        )
        return 0

    return fail(
        "no writable output directory; tried: " + "; ".join(errors)
    )


if __name__ == "__main__":
    raise SystemExit(main())
