import sys
from itertools import groupby
from helpers import DLC_DIR_NAMES
from wordinfo_lib import (
    DlcCollectionMatching,
    Issue,
    Severity,
    detect_all_issues,
    dlc_definjected_path,
    dlc_keyed_path,
    dlc_plural_path,
    load_dlc_wordinfo,
)


def main() -> None:
    dlc_wordinfos = [load_dlc_wordinfo(dlc_name) for dlc_name in DLC_DIR_NAMES]

    has_error = False
    for dlc_wordinfo in dlc_wordinfos:
        has_error |= check_wordinfo_files(dlc_wordinfo, dlc_wordinfos)

    if has_error:
        sys.exit(1)


def check_wordinfo_files(dlc_wordinfo: DlcCollectionMatching, all_dlc_wordinfos: list[DlcCollectionMatching]) -> bool:
    other_dlc_wordinfos = [other for other in all_dlc_wordinfos if other.dlc != dlc_wordinfo.dlc]

    print(f"DLC {dlc_wordinfo.dlc}")
    print(f"{dlc_plural_path(dlc_wordinfo.dlc)} vs {dlc_definjected_path(dlc_wordinfo.dlc)} + {dlc_keyed_path(dlc_wordinfo.dlc)}")

    plural_issues = detect_all_issues("Plural", dlc_wordinfo.plural, [other.plural for other in other_dlc_wordinfos])
    print_issues(plural_issues)

    case_issues = detect_all_issues("Case", dlc_wordinfo.case, [other.case for other in other_dlc_wordinfos])
    print_issues(case_issues)

    errors_count = 0
    errors_count += sum(1 for issue in plural_issues if issue.severity == Severity.ERROR)
    errors_count += sum(1 for issue in case_issues if issue.severity == Severity.ERROR)

    return errors_count > 0


def print_issues(issues: list[Issue]):
    issues = sorted(issues, key=lambda issue: issue.message)
    issues = sorted(issues, key=lambda issue: issue.entity)
    issues = sorted(issues, key=lambda issue: issue.severity.value)
    issues = sorted(issues, key=lambda issue: issue.group)
    grouped = groupby(issues, key=lambda issue: issue.group)

    for group_name, group_issues in grouped:
        print(f"    Group {group_name}:")
        for issue in group_issues:
            print(f"        {issue.severity.name}: {issue.message}")


if __name__ == '__main__':
    main()
