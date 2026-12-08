"""Cost reports as Markdown (#30).

Pure functions: they take ``total_cost`` results (#27) and return the report as a
string ending with one newline. They read and write no files.
"""

from __future__ import annotations

from carcost.compare import break_even_line

ROWS = (
    ("Depreciation", "depreciation"),
    ("Energy", "energy"),
    ("Fixed costs", "fixed"),
)


def _table(names: list[str], results: list[dict[str, float]]) -> list[str]:
    lines = [
        "| Part | " + " | ".join(names) + " |",
        "|------|" + "|".join("-" * (len(name) + 1) + ":" for name in names) + "|",
    ]
    for label, key in ROWS:
        lines.append(f"| {label} | " + " | ".join(f"{r[key]:.2f}" for r in results) + " |")
    lines.append("| **Total** | " + " | ".join(f"**{r['total']:.2f}**" for r in results) + " |")
    lines.append("| Per km | " + " | ".join(f"{r['per_km']:.2f}" for r in results) + " |")
    return lines


def _report(
    title: str, months: int, names: list[str], results: list[dict[str, float]], last: str
) -> str:
    lines = [
        f"# {title}",
        "",
        f"Ownership period: {months} months. Amounts in kr per month; per km in kr/km.",
        "",
        *_table(names, results),
        "",
        last,
    ]
    return "\n".join(lines) + "\n"


def car_report(name: str, months: int, result: dict[str, float]) -> str:
    """Return the Markdown cost report for one car."""
    return _report(
        f"Cost report: {name}",
        months,
        [name],
        [result],
        f"Driving: {result['km_per_month']:.0f} km/month.",
    )


def comparison_report(
    name_a: str, name_b: str, months: int, a: dict[str, float], b: dict[str, float]
) -> str:
    """Return the Markdown cost comparison of two cars, ending with the break-even line."""
    return _report(
        f"Cost comparison: {name_a} vs {name_b}",
        months,
        [name_a, name_b],
        [a, b],
        break_even_line(name_a, name_b, a, b),
    )
