"""WordInfo dictionaries (Case.txt / Plural.txt): which entities are required and which dictionary lines cover them.

Model (all DLCs at once, like the game, which merges the dictionaries of all DLCs):
    Line - a line of Case.txt / Plural.txt
    Need - a text that must be covered by a line of a table: a translated value or its plural form

A line covers a text if its key is the text itself or one of its prefixes ending at a word boundary
(see get_lookup_candidates, the logic of LanguageWorker_Russian.TryLookUp).

Used by the CI check check_wordinfo.py and by dictionary tools. Relative paths assume the repository root
as the current directory.

Order in this file: data types, public API, then the helpers it calls (callee below caller).
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
import xml.parsers.expat
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from helpers import DLC_DIR_NAMES, get_xml_file_paths
from wordinfo_rules import ENTITY_RULES, KEYED_GROUP, Form


REPO_ROOT = Path(__file__).resolve().parent.parent

GROUP_HEADER_PREFIX = "// "
UNDEFINED_GROUP_NAME = "Undefined"

TABLE_CASE = "Case"
TABLE_PLURAL = "Plural"
TABLE_CASE_PLURAL = "Case (мн. ч.)"     # only a label for requirements_for: the plural form in the Case table


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

class WordInfoError(Exception):
    """An error with a message meant for a translator."""


@dataclass
class Line:
    """A line of Case.txt / Plural.txt."""
    dlc: str
    table: str
    block: int          # number of the "// Group" block in the file (0 - lines before the first header)
    group: str          # name of the block
    key: str            # forms[0] in lowercase, like LanguageWordInfo
    forms: list[str]
    line_no: int        # 1-based

    @property
    def text(self) -> str:
        return self.key


@dataclass
class Need:
    """A text that must be covered by a line of the table in the DLC."""
    dlc: str
    table: str
    group: str          # def type or KEYED_GROUP of the source XML
    text: str


@dataclass
class XmlEntity:
    """A translated string that needs some dictionary forms."""
    dlc: str
    group: str
    tag: str
    value: str          # normalized
    forms: Form


class WordInfo:
    """Lines and needs of all DLCs with indexes for the lookups."""

    def __init__(self, lines: list[Line], xml_entities: list[XmlEntity]):
        self.lines: list[Line] = lines
        self.lines_by_key: dict[str, dict[str, list[Line]]] = {TABLE_CASE: {}, TABLE_PLURAL: {}}
        for line in lines:
            add_to_index(self.lines_by_key[line.table], line.key, line)

        # Needs come after the lines: plural forms of the needs are looked up in Plural lines
        self.needs: list[Need] = build_needs(xml_entities, self)
        self.needs_by_candidate: dict[str, dict[str, list[Need]]] = {TABLE_CASE: {}, TABLE_PLURAL: {}}
        for need in self.needs:
            for candidate in get_lookup_candidates(need.text):
                add_to_index(self.needs_by_candidate[need.table], candidate, need)

    def find_lines(self, table: str, text: str) -> list[Line]:
        """Lines covering the text: in every block the line with the longest matching key."""
        result: list[Line] = []
        seen_blocks: set[tuple[str, int]] = set()
        for candidate in get_lookup_candidates(text):
            for line in get_from_index(self.lines_by_key[table], candidate):
                block_id = (line.dlc, line.block)
                if block_id not in seen_blocks:
                    seen_blocks.add(block_id)
                    result.append(line)
        result.sort(key=lambda line: (DLC_DIR_NAMES.index(line.dlc), line.line_no))
        return result

    def find_needs(self, table: str, key: str) -> list[Need]:
        """Needs covered by a line with the key."""
        return list(get_from_index(self.needs_by_candidate[table], key))

    def find_plural_form(self, text: str, own_dlc: str) -> str | None:
        """What Plural lookup returns for the text: the plural form of the longest matching key + the rest of the text.
        For the same key a line of the own DLC wins, then the DLC load order. None if no line covers the text."""
        for candidate in get_lookup_candidates(text):
            lines = get_from_index(self.lines_by_key[TABLE_PLURAL], candidate)
            if len(lines) == 0:
                continue
            chosen = lines[0]
            for line in lines:
                if line.dlc == own_dlc:
                    chosen = line
                    break
            if len(chosen.forms) < 2:
                raise WordInfoError(f"{dlc_path(chosen.dlc, 'WordInfo', 'Plural.txt')}:{chosen.line_no}: в строке нет формы множественного числа")
            return normalize_entity(chosen.forms[1] + text[len(candidate):])
        return None


class Severity(Enum):
    ERROR = 0
    WARNING = 1
    INFO = 2


@dataclass
class Issue:
    severity: Severity
    group: str
    entity: str
    message: str


class Status(Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    OK = "OK"                   # covered in its own DLC
    OTHER_DLC = "OTHER_DLC"     # covered in other DLCs only (CI WARNING)
    MISSING = "MISSING"         # not covered (CI ERROR)
    PENDING = "PENDING"         # the plural form is unknown until there is a Plural line
    NOT_ENTITY = "NOT_ENTITY"   # a list field (<li>)


@dataclass
class Requirement:
    table: str
    text: str | None
    required: bool
    status: Status
    lines: list[Line] = field(default_factory=list)


@dataclass
class LocatedEntity:
    dlc: str
    group: str          # def type or KEYED_GROUP
    tag: str
    value: str | None   # None - a list field (<li>), cannot be an entity
    file: str           # path relative to the repository root
    line: int


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_wordinfo() -> WordInfo:
    lines: list[Line] = []
    xml_entities: list[XmlEntity] = []
    for dlc in DLC_DIR_NAMES:
        lines.extend(read_dictionary_lines(dlc, TABLE_CASE))
        lines.extend(read_dictionary_lines(dlc, TABLE_PLURAL))
        xml_entities.extend(read_xml_entities(dlc))
    return WordInfo(lines, xml_entities)


def detect_issues(wordinfo: WordInfo, dlc: str, table: str) -> list[Issue]:
    """CI check of one table of one DLC: every line covers a need of its group, every need is covered once."""
    issues: list[Issue] = []

    seen_lines: set[tuple[int, str]] = set()
    for line in wordinfo.lines:
        if line.dlc != dlc or line.table != table or (line.block, line.key) in seen_lines:
            continue
        seen_lines.add((line.block, line.key))
        add_issue(issues, check_line(wordinfo, line))

    for need in wordinfo.needs:
        if need.dlc == dlc and need.table == table:
            add_issue(issues, check_need(wordinfo, need))

    return issues


def locate_entity(path: str, line: int) -> LocatedEntity:
    rel_path = get_repo_relative_path(path)
    dlc, group = get_dlc_and_group(rel_path)
    tag, value = find_element_at_line(REPO_ROOT / rel_path, line)
    return LocatedEntity(dlc, group, tag, value, rel_path, line)


def requirements_for(dlc: str, group: str, tag: str, value: str | None, wordinfo: WordInfo | None = None) -> list[Requirement]:
    if value is None:
        return [Requirement(table="—", text=None, required=False, status=Status.NOT_ENTITY)]

    if wordinfo is None:
        wordinfo = load_wordinfo()

    text = normalize_entity(value)
    forms = get_entity_forms(group, tag)

    return [
        build_requirement(wordinfo, TABLE_CASE, TABLE_CASE, text, has_form(forms, Form.CASE), dlc),
        build_requirement(wordinfo, TABLE_PLURAL, TABLE_PLURAL, text, has_form(forms, Form.PLURAL), dlc),
        build_plural_case_requirement(wordinfo, text, has_form(forms, Form.PLURAL_CASE), dlc),
    ]


# ---------------------------------------------------------------------------
# CI checks
# ---------------------------------------------------------------------------

def check_line(wordinfo: WordInfo, line: Line) -> Issue | None:
    """A line must cover some need of its own group and DLC."""
    own_needs: list[Need] = []
    other_dlc_needs: list[Need] = []
    for need in wordinfo.find_needs(line.table, line.key):
        if need.dlc != line.dlc:
            other_dlc_needs.append(need)
        elif need.group == line.group:
            return None
        else:
            own_needs.append(need)

    prefix = f"Actual {line.table} entity `{line.key}`"
    if len(own_needs) > 0:
        return Issue(Severity.WARNING, line.group, line.key,
                     f"{prefix} ({line.group}) matches required entity(es) in another group(s): {format_items(own_needs, False)}")
    if len(other_dlc_needs) > 0:
        return Issue(Severity.WARNING, line.group, line.key,
                     f"{prefix} ({line.group}) is in wrong DLC, it matches required entity(es) in other DLC(s): {format_items(other_dlc_needs, True)}")
    return Issue(Severity.ERROR, line.group, line.key, f"{prefix} does not match any required entity")


def check_need(wordinfo: WordInfo, need: Need) -> Issue | None:
    """A need must be covered by exactly one line of its own DLC."""
    own_lines: list[Line] = []
    other_dlc_lines: list[Line] = []
    all_needed_there = True     # otherwise the "wrong DLC" warning is already reported for the line in the other DLC
    for line in wordinfo.find_lines(need.table, need.text):
        if line.dlc == need.dlc:
            own_lines.append(line)
        else:
            other_dlc_lines.append(line)
            if not is_needed_in_own_dlc(wordinfo, line):
                all_needed_there = False

    prefix = f"Required entity `{need.text}` ({need.group})"
    if len(own_lines) > 1:
        return Issue(Severity.INFO, need.group, need.text,
                     f"{prefix} has {len(own_lines)} actual matches in {need.table}: {format_items(own_lines, False)}")
    if len(own_lines) == 1:
        return None
    if len(other_dlc_lines) == 0:
        return Issue(Severity.ERROR, need.group, need.text, f"{prefix} has no actual matches in {need.table}")
    if all_needed_there:
        return Issue(Severity.WARNING, need.group, need.text,
                     f"{prefix} has actual matches in {need.table} of other DLC(s) only: {format_items(other_dlc_lines, True)}")
    return None


def is_needed_in_own_dlc(wordinfo: WordInfo, line: Line) -> bool:
    for need in wordinfo.find_needs(line.table, line.key):
        if need.dlc == line.dlc:
            return True
    return False


def format_items(items: list[Line] | list[Need], include_dlc: bool) -> str:
    """'text' (group[, DLC]), ... sorted."""
    ordered = sorted(items, key=lambda item: (item.dlc, item.group, item.text))
    parts: list[str] = []
    for item in ordered:
        if include_dlc:
            parts.append(f"'{item.text}' ({item.group}, {item.dlc})")
        else:
            parts.append(f"'{item.text}' ({item.group})")
    return ", ".join(parts)


def add_issue(issues: list[Issue], issue: Issue | None) -> None:
    if issue is not None:
        issues.append(issue)


# ---------------------------------------------------------------------------
# Requirements of one entity
# ---------------------------------------------------------------------------

def build_plural_case_requirement(wordinfo: WordInfo, text: str, required: bool, own_dlc: str) -> Requirement:
    """The plural form must be declined. Until Plural.txt gives the plural form, the requirement is pending."""
    if not required:
        return Requirement(TABLE_CASE_PLURAL, text=None, required=False, status=Status.NOT_REQUIRED)

    plural_form = wordinfo.find_plural_form(text, own_dlc)
    if plural_form is None:
        return Requirement(TABLE_CASE_PLURAL, text=None, required=True, status=Status.PENDING)
    return build_requirement(wordinfo, TABLE_CASE_PLURAL, TABLE_CASE, plural_form, True, own_dlc)


def build_requirement(wordinfo: WordInfo, label: str, table: str, text: str, required: bool, own_dlc: str) -> Requirement:
    lines = wordinfo.find_lines(table, text)

    status = Status.NOT_REQUIRED
    if required:
        status = Status.MISSING
        for line in lines:
            status = Status.OTHER_DLC
            if line.dlc == own_dlc:
                status = Status.OK
                break

    return Requirement(label, text, required, status, lines)


# ---------------------------------------------------------------------------
# Needs
# ---------------------------------------------------------------------------

def build_needs(xml_entities: list[XmlEntity], wordinfo: WordInfo) -> list[Need]:
    """Needs of all entities without duplicates. A PLURAL_CASE entity without a Plural line adds no Case need:
    the missing Plural line is reported by the Plural check."""
    result: list[Need] = []
    seen: set[tuple[str, str, str, str]] = set()
    for entity in xml_entities:
        if has_form(entity.forms, Form.CASE):
            add_need(result, seen, Need(entity.dlc, TABLE_CASE, entity.group, entity.value))
        if has_form(entity.forms, Form.PLURAL):
            add_need(result, seen, Need(entity.dlc, TABLE_PLURAL, entity.group, entity.value))
        if has_form(entity.forms, Form.PLURAL_CASE):
            plural_form = wordinfo.find_plural_form(entity.value, entity.dlc)
            if plural_form is not None:
                add_need(result, seen, Need(entity.dlc, TABLE_CASE, entity.group, plural_form))
    return result


def add_need(needs: list[Need], seen: set[tuple[str, str, str, str]], need: Need) -> None:
    need_id = (need.dlc, need.table, need.group, need.text)
    if need_id not in seen:
        seen.add(need_id)
        needs.append(need)


def get_lookup_candidates(text: str) -> list[str]:
    """The text and its prefixes ending before a space, longest first. Logic from LanguageWorker_Russian.TryLookUp."""
    result: list[str] = []
    length = len(text)
    while length > 0:
        result.append(text[:length])
        length = text.rfind(" ", 0, length)
    return result


def normalize_entity(text: str) -> str:
    """Like LanguageWorker_Russian.TryLookUp: key.ToLower().Trim()."""
    return text.lower().strip()


def add_to_index(index: dict, key: str, item: object) -> None:
    if key not in index:
        index[key] = []
    index[key].append(item)


def get_from_index(index: dict, key: str) -> list:
    if key in index:
        return index[key]
    return []


# ---------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------

def read_dictionary_lines(dlc: str, table: str) -> list[Line]:
    """A missing file has no lines. Lines before the first header belong to the "Undefined" block."""
    result: list[Line] = []
    path = dlc_path(dlc, "WordInfo", table + ".txt")
    if not os.path.isfile(path):
        return result

    block = 0
    group = UNDEFINED_GROUP_NAME
    with open(path, encoding="utf-8-sig") as file:
        line_no = 0
        for raw_line in file.readlines():
            line_no += 1
            text = raw_line.strip()
            if text.startswith(GROUP_HEADER_PREFIX):
                block += 1
                group = text.removeprefix(GROUP_HEADER_PREFIX)
            elif text != "":
                forms: list[str] = []
                for form in text.split(";"):
                    forms.append(form.strip())
                result.append(Line(dlc, table, block, group, forms[0].lower(), forms, line_no))
    return result


def read_xml_entities(dlc: str) -> list[XmlEntity]:
    """Elements that need some forms, from the folders that some rule refers to (each file is parsed once)."""
    result: list[XmlEntity] = []
    for group in get_rule_groups():
        folder = dlc_path(dlc, "Keyed") if group == KEYED_GROUP else dlc_path(dlc, "DefInjected", group)
        for xml_file in get_xml_file_paths(folder):
            for element in ET.parse(xml_file).iter():
                if element.text is None:
                    continue
                forms = get_entity_forms(group, element.tag)
                if forms != Form.NONE:
                    result.append(XmlEntity(dlc, group, element.tag, normalize_entity(element.text), forms))
    return result


def get_entity_forms(group: str, tag: str) -> Form:
    """Union of the forms of all rules matching the tag."""
    forms = Form.NONE
    for rule in ENTITY_RULES:
        if rule.matches(group, tag):
            forms = forms | rule.forms
    return forms


def has_form(forms: Form, form: Form) -> bool:
    return (forms & form) == form


def get_rule_groups() -> list[str]:
    result: list[str] = []
    for rule in ENTITY_RULES:
        if rule.group not in result:
            result.append(rule.group)
    return result


def dlc_path(dlc: str, *parts: str) -> str:
    """A path inside a DLC folder, relative to the repository root."""
    return os.path.join(dlc, *parts)


# ---------------------------------------------------------------------------
# Locating an entity by file and line
# ---------------------------------------------------------------------------

def get_repo_relative_path(path: str) -> str:
    abs_path = os.path.abspath(path if os.path.isabs(path) else REPO_ROOT / path)
    root = str(REPO_ROOT)
    if os.path.normcase(os.path.commonpath([abs_path, root])) != os.path.normcase(root):
        raise WordInfoError(f"Файл не из репозитория локализации: {path}")
    if not os.path.isfile(abs_path):
        raise WordInfoError(f"Файл не найден: {path}")
    return os.path.relpath(abs_path, root)


def get_dlc_and_group(rel_path: str) -> tuple[str, str]:
    """<DLC>/DefInjected/<Type>/....xml -> (DLC, Type); <DLC>/Keyed/....xml -> (DLC, Keyed)."""
    parts = Path(rel_path).parts
    if len(parts) >= 3 and parts[-1].lower().endswith(".xml"):
        for dlc in DLC_DIR_NAMES:
            if dlc.lower() == parts[0].lower():
                if len(parts) >= 4 and parts[1].lower() == "definjected":
                    return dlc, parts[2]
                if parts[1].lower() == "keyed":
                    return dlc, KEYED_GROUP
    raise WordInfoError(f"Файл не из <DLC>/DefInjected/<Тип>/ или <DLC>/Keyed/: {rel_path}")


def find_element_at_line(abs_path: Path, line: int) -> tuple[str, str | None]:
    """Tag and text of the direct child of the XML root that contains the line.
    For an element with children and no own text (a list field) the value is None."""
    try:
        line_ranges = TopLevelLineRanges().read(abs_path)
        children = list(ET.parse(abs_path).getroot())
    except (xml.parsers.expat.ExpatError, ET.ParseError) as error:
        raise WordInfoError(f"Не удалось разобрать XML {abs_path}: {error}")

    for index in range(len(line_ranges)):
        start, end = line_ranges[index]
        if start <= line <= end:
            element = children[index]
            text = element.text if element.text is not None else ""
            if len(element) > 0 and text.strip() == "":
                return element.tag, None
            return element.tag, text

    raise WordInfoError(f"На строке {line} нет тега. Поставьте курсор на строку с тегом.")


class TopLevelLineRanges:
    """First and last line of every direct child of the XML root (ElementTree does not keep line numbers)."""

    def __init__(self):
        self.depth: int = 0
        self.ranges: list[tuple[int, int]] = []
        self.start_line: int = 0
        self.parser = xml.parsers.expat.ParserCreate()
        self.parser.StartElementHandler = self.on_start
        self.parser.EndElementHandler = self.on_end

    def read(self, abs_path: Path) -> list[tuple[int, int]]:
        with open(abs_path, "rb") as file:
            self.parser.ParseFile(file)
        return self.ranges

    def on_start(self, tag: str, attributes: dict[str, str]) -> None:
        self.depth += 1
        if self.depth == 2:
            self.start_line = self.parser.CurrentLineNumber

    def on_end(self, tag: str) -> None:
        if self.depth == 2:
            self.ranges.append((self.start_line, self.parser.CurrentLineNumber))
        self.depth -= 1
