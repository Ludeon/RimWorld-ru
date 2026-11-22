"""CI check: WordInfo/Case.txt and WordInfo/Plural.txt of every DLC cover the required entities and nothing else."""
from __future__ import annotations

import sys

from helpers import DLC_DIR_NAMES
from wordinfo_lib import TABLE_CASE, TABLE_PLURAL, Issue, Severity, detect_issues, dlc_path, load_wordinfo


def main() -> None:
    wordinfo = load_wordinfo()

    has_error = False
    for dlc in DLC_DIR_NAMES:
        print(f"DLC {dlc}")
        print(f"{dlc_path(dlc, 'WordInfo', 'Plural.txt')} vs {dlc_path(dlc, 'DefInjected')} + {dlc_path(dlc, 'Keyed')}")

        for table in [TABLE_PLURAL, TABLE_CASE]:
            issues = detect_issues(wordinfo, dlc, table)
            print_issues(issues)
            if any(issue.severity == Severity.ERROR for issue in issues):
                has_error = True

    if has_error:
        sys.exit(1)


def print_issues(issues: list[Issue]) -> None:
    ordered = sorted(issues, key=lambda issue: (issue.group, issue.severity.value, issue.entity, issue.message))

    current_group: str | None = None
    for issue in ordered:
        if issue.group != current_group:
            current_group = issue.group
            print(f"    Group {current_group}:")
        print(f"        {issue.severity.name}: {issue.message}")


if __name__ == "__main__":
    main()
