"""MarkupSafe escape benchmarks using pyperf.

Benchmarks the ``escape`` function across different implementations
(native Python vs. C speedups), input patterns, and escape profiles.

Escape profiles allow comparing different HTML entity encoding strategies:

- **standard** uses the canonical HTML5 named entities where available.
- **numeric** uses only numeric character references.
- **minimal** escapes only the three characters required by the XML spec.

Usage examples::

    # Default: benchmark native vs speedups for all cases
    python bench.py

    # Benchmark only the 'numeric' escape profile
    python bench.py --profile numeric

    # Benchmark specific cases
    python bench.py --cases "short escape" "long escape"

    # Benchmark only the native implementation
    python bench.py --implementations native
"""

import argparse
import subprocess
import sys

from markupsafe._native import HTML_ESCAPE_TABLE
from markupsafe._native import _make_escape_inner

# ---------------------------------------------------------------------------
# Escape profiles
# ---------------------------------------------------------------------------

# Named escape profiles for benchmarking different strategies. Each profile
# is a replacement table compatible with ``_make_escape_inner``.

ESCAPE_PROFILES: dict[str, tuple[tuple[str, str], ...]] = {
    "standard": HTML_ESCAPE_TABLE,
    "numeric": (
        ("&", "&#38;"),
        (">", "&#62;"),
        ("<", "&#60;"),
        ("'", "&#39;"),
        ('"', "&#34;"),
    ),
    "minimal": (
        ("&", "&amp;"),
        ("<", "&lt;"),
        (">", "&gt;"),
    ),
}

# ---------------------------------------------------------------------------
# Benchmark data
# ---------------------------------------------------------------------------

# Benchmark test data: (name, Python expression for the input string).
BENCH_CASES: dict[str, str] = {
    "short escape": '"<strong>Hello, World!</strong>"',
    "long escape": '"Hello, World!" * 1000',
    "short plain": '"Hello, World!"',
    "long plain": '"Hello, World!" * 1000',
    "long suffix": '"<strong>Hello, World!</strong>" + "x" * 100_000',
}

# Implementation modules to benchmark.
IMPLEMENTATIONS: tuple[str, ...] = ("native", "speedups")


# ---------------------------------------------------------------------------
# Benchmark helpers
# ---------------------------------------------------------------------------


def build_setup_code(mod: str, s_expr: str) -> str:
    """Build the pyperf setup code that loads an escape implementation.

    :param mod: Implementation module name (``'native'`` or ``'speedups'``).
    :param s_expr: Python expression that evaluates to the test string.
    :return: Multi-line setup code string.
    """
    return (
        "import markupsafe\n"
        f"from markupsafe._{mod} import _escape_inner\n"
        "markupsafe._escape_inner = _escape_inner\n"
        "from markupsafe import escape\n"
        f"s = {s_expr}"
    )


def build_profile_setup_code(profile_name: str, s_expr: str) -> str:
    """Build pyperf setup code for a profile-based benchmark.

    :param profile_name: Name of the escape profile to load.
    :param s_expr: Python expression that evaluates to the test string.
    :return: Multi-line setup code string.
    """
    return (
        "from bench import ESCAPE_PROFILES\n"
        "from markupsafe._native import _make_escape_inner\n"
        f"escape = _make_escape_inner(ESCAPE_PROFILES[{profile_name!r}])\n"
        f"s = {s_expr}"
    )


def run_benchmark(
    name: str,
    mod: str,
    s_expr: str,
    extra_args: list[str] | None = None,
) -> subprocess.CompletedProcess[bytes]:
    """Run a single pyperf timeit benchmark for an implementation.

    :param name: Human-readable benchmark name.
    :param mod: Implementation module name.
    :param s_expr: Python expression for the test string.
    :param extra_args: Additional arguments forwarded to pyperf.
    :return: Completed process result.
    """
    cmd = [
        sys.executable,
        "-m",
        "pyperf",
        "timeit",
        "--name",
        f"{name} {mod}",
        "-s",
        build_setup_code(mod, s_expr),
        "escape(s)",
    ]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd)


def run_profile_benchmark(
    profile_name: str,
    name: str,
    s_expr: str,
    extra_args: list[str] | None = None,
) -> subprocess.CompletedProcess[bytes]:
    """Run a pyperf benchmark using a custom escape profile.

    :param profile_name: Name of the escape profile.
    :param name: Human-readable benchmark name.
    :param s_expr: Python expression for the test string.
    :param extra_args: Additional arguments forwarded to pyperf.
    :return: Completed process result.
    """
    cmd = [
        sys.executable,
        "-m",
        "pyperf",
        "timeit",
        "--name",
        f"{name} {profile_name}",
        "-s",
        build_profile_setup_code(profile_name, s_expr),
        "escape(s)",
    ]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.run(cmd)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the benchmark runner.

    :param argv: Argument list (defaults to ``sys.argv[1:]``).
    :return: Parsed namespace.
    """
    parser = argparse.ArgumentParser(
        description="Run MarkupSafe escape benchmarks.",
    )
    parser.add_argument(
        "--profile",
        choices=list(ESCAPE_PROFILES),
        default=None,
        help=(
            "Run benchmarks with a specific escape profile instead of "
            "comparing implementations."
        ),
    )
    parser.add_argument(
        "--cases",
        nargs="+",
        choices=list(BENCH_CASES),
        default=None,
        help="Run only specific benchmark cases.",
    )
    parser.add_argument(
        "--implementations",
        nargs="+",
        choices=list(IMPLEMENTATIONS),
        default=list(IMPLEMENTATIONS),
        help="Which implementations to benchmark (default: both).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Entry point for the benchmark runner.

    :param argv: Argument list (defaults to ``sys.argv[1:]``).
    """
    args = parse_args(argv)

    cases = (
        {k: BENCH_CASES[k] for k in args.cases}
        if args.cases
        else BENCH_CASES
    )

    if args.profile:
        for case_name, s_expr in cases.items():
            run_profile_benchmark(args.profile, case_name, s_expr)
    else:
        for case_name, s_expr in cases.items():
            for mod in args.implementations:
                run_benchmark(case_name, mod, s_expr)


if __name__ == "__main__":
    main()
