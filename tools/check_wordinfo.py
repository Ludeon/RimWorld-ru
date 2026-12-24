"""CI check: WordInfo/Case.txt and WordInfo/Plural.txt of every DLC cover the required entities and nothing else."""
from __future__ import annotations

import sys

from helpers import DLC_DIR_NAMES
from wordinfo_lib import Table, Issue, Severity, detect_issues, dlc_path, WordInfoDB, NeedsDB


def main() -> None:
    wordinfo_db = WordInfoDB()
    needs_db = NeedsDB(wordinfo_db)

    has_error = False
    for dlc in DLC_DIR_NAMES:
        print(f"DLC {dlc}")
        print(f"{dlc_path(dlc, 'WordInfo', 'Plural.txt')} vs {dlc_path(dlc, 'DefInjected')} + {dlc_path(dlc, 'Keyed')}")

        for table in [Table.PLURAL, Table.CASE]:
            issues = detect_issues(wordinfo_db, needs_db, dlc, table)
            print_issues(issues)
            if any(issue.severity == Severity.ERROR for issue in issues):
                has_error = True

    if has_error:
        sys.exit(1)


def print_issues(issues: list[Issue]) -> None:
    ordered = sorted(issues, key=lambda issue: (issue.block, issue.severity.value, issue.entity, issue.message))

    current_group: str | None = None
    for issue in ordered:
        if issue.block != current_group:
            current_group = issue.block
            print(f"    Group {current_group}:")
        print(f"        {issue.severity.name}: {issue.message}")


if __name__ == "__main__":
    main()
