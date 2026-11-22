"""CI check: WordInfo/Case.txt and WordInfo/Plural.txt of every DLC cover the required entities and nothing else."""
from __future__ import annotations

import sys

from wordinfo_lib import (
    DlcWordInfo,
    Issue,
    Severity,
    TableState,
    detect_all_issues,
    dlc_definjected_path,
    dlc_keyed_path,
    dlc_plural_path,
    load_all_dlcs,
)


def main() -> None:
    dlcs = load_all_dlcs()

    has_error = False
    for dlc in dlcs.values():
        if check_dlc(dlc, list(dlcs.values())):
            has_error = True

    if has_error:
        sys.exit(1)


def check_dlc(dlc: DlcWordInfo, all_dlcs: list[DlcWordInfo]) -> bool:
    """Prints the issues of one DLC. Returns True if there are errors."""
    other_plural_states: list[TableState] = []
    other_case_states: list[TableState] = []
    for other in all_dlcs:
        if other.name != dlc.name:
            other_plural_states.append(other.plural)
            other_case_states.append(other.case)

    print(f"DLC {dlc.name}")
    print(f"{dlc_plural_path(dlc.name)} vs {dlc_definjected_path(dlc.name)} + {dlc_keyed_path(dlc.name)}")

    plural_issues = detect_all_issues(dlc.plural, other_plural_states)
    print_issues(plural_issues)

    case_issues = detect_all_issues(dlc.case, other_case_states)
    print_issues(case_issues)

    return count_errors(plural_issues) + count_errors(case_issues) > 0


def print_issues(issues: list[Issue]) -> None:
    ordered = sorted(issues, key=lambda issue: (issue.group, issue.severity.value, issue.entity, issue.message))

    current_group: str | None = None
    for issue in ordered:
        if issue.group != current_group:
            current_group = issue.group
            print(f"    Group {current_group}:")
        print(f"        {issue.severity.name}: {issue.message}")


def count_errors(issues: list[Issue]) -> int:
    count = 0
    for issue in issues:
        if issue.severity == Severity.ERROR:
            count += 1
    return count


if __name__ == "__main__":
    main()
