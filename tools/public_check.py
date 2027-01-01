"""Run offline from a plain checkout, GitHub archive or submodule checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=ROOT):
    subprocess.run(args, check=True, cwd=cwd)


def main():
    run(sys.executable, "-B", "checks/test_probe.py")
    with tempfile.TemporaryDirectory(prefix="b4q-") as tmp:
        work = Path(tmp)
        patch = ROOT / "patches/yudi-b4q-inner.patch"
        # b4q/ is entirely new in the patch. Do not touch the user's checkout.
        run("git", "init", "-q", cwd=work)
        run("git", "apply", "--include=b4q/**", patch, cwd=work)
        port = ROOT / "sources/b4q-macos/b4q"
        if (port / "inner/board.h").exists():
            for f in (work / "b4q").rglob("*"):
                if f.is_file() and f.read_bytes() != (port / f.relative_to(work / "b4q")).read_bytes():
                    raise SystemExit(f"Submodule and patch differ at {f.name}")
        inner = work / "b4q/inner"
        smmu = ROOT / "third_party/ArmSmmu4K"
        pm4 = ROOT / "third_party/AdrenoPM4"
        sources = [inner / f for f in ("diag.c", "efi.c", "ufs.c", "stm.c", "gpu.c")]
        binary = work / "check"
        run(os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra", "-Werror",
            "-I", inner, "-I", smmu, "-I", pm4, "checks/public.c", *sources,
            smmu / "ArmSmmu4KPaged.c", pm4 / "AdrenoPM4.c", "-o", binary)
        run(binary, cwd=work)


if __name__ == "__main__":
    main()
