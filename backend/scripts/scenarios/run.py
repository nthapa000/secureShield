"""Run brief scenarios against the running stack: python -m scripts.scenarios.run [number]."""

import importlib
import pkgutil
import sys

import httpx

BASE_URL = "http://localhost:8000"
TRACK_PACKAGES = ["scripts.scenarios.a", "scripts.scenarios.b", "scripts.scenarios.c"]


# Find modules named sNN_*.py in the three track folders.
def discover() -> dict[int, str]:
    """Map scenario number to module name."""
    found = {}
    for package_name in TRACK_PACKAGES:
        package = importlib.import_module(package_name)
        for info in pkgutil.iter_modules(package.__path__):
            if info.name.startswith("s") and info.name[1:3].isdigit():
                found[int(info.name[1:3])] = f"{package_name}.{info.name}"
    return found


# Each scenario module has run(client) -> list of failure messages.
def main() -> int:
    """Run all (or one) scenarios and print PASS or FAIL for each."""
    wanted = int(sys.argv[1]) if len(sys.argv) > 1 else None
    scenarios = {n: m for n, m in sorted(discover().items()) if wanted in (None, n)}
    if not scenarios:
        print("no scenarios found yet")
        return 0
    failed = 0
    with httpx.Client(base_url=BASE_URL, timeout=10) as client:
        for number, module_name in scenarios.items():
            failures = importlib.import_module(module_name).run(client)
            print(f"scenario {number:>2}: {'PASS' if not failures else 'FAIL'}")
            for message in failures:
                print(f"    - {message}")
            failed += bool(failures)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
