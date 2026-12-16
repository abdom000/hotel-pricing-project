"""Shared by all server tests: one option to run the tests phase by phase."""

from collections import Counter

phase_of: dict[str, int] = {}


def pytest_addoption(parser):
    parser.addoption("--phase", type=int, help="only the tests of this phase and earlier ones")


def pytest_collection_modifyitems(config, items):
    """A test without a phase belongs to phase 0: it has to pass from the beginning."""
    for item in items:
        marker = item.get_closest_marker("phase")
        phase_of[item.nodeid] = marker.args[0] if marker else 0
    last = config.getoption("--phase")
    if last is not None:
        later = [item for item in items if phase_of[item.nodeid] > last]
        config.hook.pytest_deselected(items=later)
        items[:] = [item for item in items if phase_of[item.nodeid] <= last]


def pytest_terminal_summary(terminalreporter):
    results = Counter()
    for result in ("passed", "failed", "error"):
        for report in terminalreporter.stats.get(result, []):
            results[phase_of[report.nodeid], result] += 1
    for phase in sorted({phase for phase, _ in results}):
        counts = [f"{n} {result}" for (p, result), n in sorted(results.items()) if p == phase]
        terminalreporter.write_line(f"phase {phase:>2}: {', '.join(counts)}")
