"""Build every symbol and compare it with the expected output.

    python scripts/check_output.py            # build, compare, exit 1 on any difference
    python scripts/check_output.py --update   # build and rewrite the expected list

The expected output is `tests/expected_output.sha256`: one line per generated file, in the
format of `sha256sum`, with the path relative to the output folder. Run this check before
a release and after any change of the eedesigncore pin. A difference names each added,
missing or changed file; a change is then either intended (run `--update` and say why in
CHANGELOG.md) or a defect.

Each symbol names the package version that wrote it (`generator_version`), which changes
with every release. That value is left out of the hash, so the list changes only when the
content does. The generators run in parallel, one process each, with `--allow-dirty`, so the
check also runs in a source tree with uncommitted changes.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from importlib import resources
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "tests" / "expected_output.sha256"
GENERATORS = ("bjt", "diode", "igbt", "jfet", "led", "mosfet", "opamp.single", "opamp.dual")
CONFIGS = {"opamp.single": "single_opamp_parts.yaml", "opamp.dual": "dual_opamp_parts.yaml"}
VERSION_TEXT = re.compile(rb'(\(generator_version ")[^"]*(")')


def _strip_version(data: bytes) -> bytes:
    return VERSION_TEXT.sub(rb"\1\2", data)


def build(output: Path) -> None:
    output.mkdir(parents=True)
    opamp = resources.files("eedesignsymbols.generators.opamp")
    commands = []
    for name in GENERATORS:
        command = [sys.executable, "-X", "utf8", "-m", f"eedesignsymbols.generators.{name}"]
        if name in CONFIGS:
            command += ["--config", str(opamp.joinpath(CONFIGS[name]))]
        commands.append(command + ["--dir", str(output), "--no-preview", "--allow-dirty"])

    def run(command: list[str]) -> tuple[list[str], subprocess.CompletedProcess]:
        return command, subprocess.run(command, capture_output=True, text=True, check=False)

    with ThreadPoolExecutor(max_workers=len(commands)) as pool:
        for command, result in pool.map(run, commands):
            if result.returncode != 0:
                sys.stderr.write(result.stdout[-2000:] + result.stderr[-4000:])
                raise SystemExit(f"generator failed: {command[4]}")


def hashes(output: Path) -> dict[str, str]:
    found = {}
    for path in sorted(output.rglob("*")):
        if path.is_file():
            found[path.relative_to(output).as_posix()] = hashlib.sha256(
                _strip_version(path.read_bytes())
            ).hexdigest()
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--update", action="store_true", help="rewrite the expected list")
    args = parser.parse_args(argv)
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "library"
        build(output)
        actual = hashes(output)
    took = time.monotonic() - start
    if args.update:
        EXPECTED.write_text(
            "".join(f"{digest}  {name}\n" for name, digest in actual.items()), encoding="utf-8"
        )
        print(f"wrote {EXPECTED.relative_to(ROOT)}: {len(actual)} files, built in {took:.0f} s")
        return 0
    expected = {}
    for line in EXPECTED.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    added = sorted(set(actual) - set(expected))
    missing = sorted(set(expected) - set(actual))
    changed = sorted(n for n in set(actual) & set(expected) if actual[n] != expected[n])
    for label, names in (("added", added), ("missing", missing), ("changed", changed)):
        for name in names:
            print(f"{label:8} {name}")
    same = len(actual) - len(added) - len(changed)
    print(
        f"{same} of {len(expected)} expected files identical; {len(added)} added, "
        f"{len(missing)} missing, {len(changed)} changed; built in {took:.0f} s"
    )
    return 1 if added or missing or changed else 0


if __name__ == "__main__":
    sys.exit(main())
