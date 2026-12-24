#!/usr/bin/env python3
"""CLI для словарей WordInfo (Case.txt / Plural.txt).

Подкоманда `status` показывает, в какие коллекции должна попасть сущность
(по строке файла локализации или по явным --dlc/--block/--tag/--value) и чем
она уже покрыта. Это отчёт: код выхода всегда 0, ошибки пути/XML печатаются
в stderr.

Примеры:
  python tools/wordinfo.py status "Core/DefInjected/ThingDef/Weapons_Melee.xml" 123
  python tools/wordinfo.py status --dlc Core --block ThingDef --tag "Weapons_Melee.label" --value "нож"
  python tools/wordinfo.py status --json "Core/DefInjected/ThingDef/Weapons_Melee.xml" 123

Логика «нужна/не нужна запись» — в wordinfo_rules.py, модель и вычисление
требований — в wordinfo_lib.py.
"""
from __future__ import annotations

import argparse
import json
import sys

from wordinfo_lib import (
    LocatedEntity,
    Requirement,
    RequirementKind,
    WordInfoError,
    locate_entity,
    requirements_for,
)


def collection_name(kind: RequirementKind) -> str | None:
    """Имя коллекции для колонки таблицы / поля --json."""
    if kind == RequirementKind.CASE:
        return "Case.txt"
    if kind == RequirementKind.PLURAL:
        return "Plural.txt"
    if kind == RequirementKind.CASE_PLURAL:
        return "Case.txt (мн. ч.)"
    return None


def actual_groups(req: Requirement) -> list[str]:
    """Уникальные имена блоков строк, покрывающих сущность, в порядке появления."""
    result: list[str] = []
    for line in req.lines:
        if line.block not in result:
            result.append(line.block)
    return result


def format_groups(groups: list[str]) -> str:
    return ", ".join(groups) if groups else "—"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordinfo.py",
        description="Работа со словарями WordInfo (Case.txt / Plural.txt).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="Показать, в какие коллекции нужна сущность и чем она покрыта.")
    status.add_argument("file", nargs="?", help="Файл локализации (<DLC>/DefInjected/<Тип>/… или <DLC>/Keyed/…).")
    status.add_argument("line", nargs="?", type=int, help="Номер строки (1-based) в файле.")
    status.add_argument("--dlc", help="Явное задание: имя DLC.")
    status.add_argument("--block", help="Явное задание: тип дефа (папка DefInjected) или Keyed.")
    status.add_argument("--tag", help="Явное задание: тег (имя поля).")
    status.add_argument("--value", help="Явное задание: значение (переводимый текст).")
    status.add_argument("--json", action="store_true", help="Вывод структурой (массив объектов).")

    return parser


def get_entity(args: argparse.Namespace) -> LocatedEntity:
    """Собрать LocatedEntity из позиционных аргументов либо из явных --dlc/--block/--tag/--value."""
    has_positional = args.file is not None or args.line is not None
    has_named = any(value is not None for value in (args.dlc, args.block, args.tag, args.value))

    if has_positional and has_named:
        raise WordInfoError("Укажите либо <file> <line>, либо --dlc/--block/--tag/--value, но не то и другое.")

    if args.file is not None:
        if args.line is None:
            raise WordInfoError("Укажите номер строки вторым аргументом: status <file> <line>.")
        return locate_entity(args.file, args.line)

    if has_named:
        missing = [
            name for name, value in
            (("--dlc", args.dlc), ("--block", args.block), ("--tag", args.tag), ("--value", args.value))
            if value is None
        ]
        if missing:
            raise WordInfoError("Для явного задания сущности не хватает: " + ", ".join(missing) + ".")
        return LocatedEntity(args.dlc, args.block, args.tag, args.value)

    raise WordInfoError("Укажите <file> <line> или --dlc/--block/--tag/--value.")


def to_json(entity: LocatedEntity, reqs: list[Requirement]) -> list[dict[str, object]]:
    return [
        {
            "collection": collection_name(req.kind),
            "kind": req.kind.name,
            "required_group": entity.block,
            "actual_groups": actual_groups(req),
            "status": req.status.name,
            "text": req.text,
        }
        for req in reqs
    ]


def print_table(entity: LocatedEntity, reqs: list[Requirement]) -> None:
    value_display = f'"{entity.value}"' if entity.value is not None else "—"
    print(" / ".join([entity.dlc, entity.block, entity.tag, value_display]))
    print()

    headers = ["collection", "required group", "actual group(s)", "status"]
    rows = [
        [collection_name(req.kind) or "—", entity.block, format_groups(actual_groups(req)), req.status.name]
        for req in reqs
    ]

    widths = [
        max(len(row[index]) for row in [headers] + rows)
        for index in range(len(headers))
    ]

    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    for row in rows:
        print("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)))


def main() -> int:
    args = build_parser().parse_args()

    try:
        entity = get_entity(args)
        reqs = requirements_for(entity)
    except WordInfoError as error:
        print(f"wordinfo: {error}", file=sys.stderr)
        return 0

    if args.json:
        print(json.dumps(to_json(entity, reqs), ensure_ascii=False, indent=2))
    else:
        print_table(entity, reqs)

    return 0


if __name__ == "__main__":
    sys.exit(main())
