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
from wordinfo_rules import ENTITY_RULES, KEYED_BLOCK, Form


REPO_ROOT = Path(__file__).resolve().parent.parent

BLOCK_HEADER_PREFIX = "// "
UNDEFINED_BLOCK_NAME = "Undefined"

class Table(Enum):
    CASE = "Case"
    PLURAL = "Plural"

# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

class WordInfoError(Exception):
    """An error with a message meant for a translator."""


@dataclass
class Line:
    """A line of Case.txt / Plural.txt."""
    dlc: str
    table: Table
    block: str          # name of the block
    key: str            # forms[0] in lowercase, like LanguageWordInfo
    forms: list[str]
    line_no: int        # 1-based

    @property
    def text(self) -> str:
        return self.key


@dataclass(frozen=True)
class Need:
    """A text that must be covered by a line of the table in the DLC. Compared by value (can be put into a set)."""
    dlc: str
    table: Table
    block: str          # def type or KEYED_BLOCK of the source XML
    text: str


@dataclass
class XmlEntity:
    """A translated string that needs some dictionary forms."""
    dlc: str
    block: str
    tag: str
    value: str          # normalized
    forms: Form


class WordInfo:
    """Lines and needs of all DLCs with indexes for the lookups."""

    def __init__(self, lines: list[Line], xml_entities: list[XmlEntity]):
        self.lines: list[Line] = lines
        self.lines_by_key: dict[Table, dict[str, list[Line]]] = {Table.CASE: {}, Table.PLURAL: {}}
        for line in lines:
            self.lines_by_key[line.table].setdefault(line.key, []).append(line)

        # Needs come after the lines: plural forms of the needs are looked up in Plural lines
        self.needs: list[Need] = build_needs(xml_entities, self.lines_by_key[Table.PLURAL])
        self.needs_by_candidate: dict[Table, dict[str, list[Need]]] = {Table.CASE: {}, Table.PLURAL: {}}
        for need in self.needs:
            for candidate in get_lookup_candidates(need.text):
                self.needs_by_candidate[need.table].setdefault(candidate, []).append(need)

    def find_lines(self, table: Table, text: str) -> list[Line]:
        """Lines covering the text: in every block the line with the longest matching key."""
        lines_for_text: list[Line] = []
        seen_blocks: set[tuple[str, str]] = set()
        for candidate in get_lookup_candidates(text):
            for line_for_candidate in self.lines_by_key[table].get(candidate, []):
                block_id = (line_for_candidate.dlc, line_for_candidate.block)
                if block_id not in seen_blocks:
                    seen_blocks.add(block_id)
                    lines_for_text.append(line_for_candidate)
        lines_for_text.sort(key=lambda line: (DLC_DIR_NAMES.index(line.dlc), line.line_no))
        return lines_for_text

    def find_needs(self, table: Table, key: str) -> list[Need]:
        """Needs covered by a line with the key."""
        return list(self.needs_by_candidate[table].get(key, []))

    def find_plural_form(self, text: str, dlc: str) -> str | None:
        return find_best_plural_form(self.lines_by_key[Table.PLURAL], text, dlc)

class Severity(Enum):
    ERROR = 0
    WARNING = 1
    INFO = 2


@dataclass
class Issue:
    severity: Severity
    block: str
    entity: str
    message: str


class Status(Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    OK = "OK"                   # covered in its own DLC
    OTHER_DLC = "OTHER_DLC"     # covered in other DLCs only (CI WARNING)
    MISSING = "MISSING"         # not covered (CI ERROR)
    PENDING = "PENDING"         # the plural form is unknown until there is a Plural line
    NOT_ENTITY = "NOT_ENTITY"   # a list field (<li>)


class RequirementKind(Enum):
    NONE = "—"
    CASE = "Case"
    PLURAL = "Plural"
    CASE_PLURAL = "Case(Plural)"


@dataclass
class Requirement:
    """Output class for a tool"""
    kind: RequirementKind
    text: str | None
    status: Status
    lines: list[Line] = field(default_factory=list[Line])


@dataclass
class LocatedEntity:
    dlc: str
    block: str          # def type or KEYED_BLOCK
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
        lines.extend(read_dictionary_lines(dlc, Table.CASE))
        lines.extend(read_dictionary_lines(dlc, Table.PLURAL))
        xml_entities.extend(read_xml_entities(dlc))
    return WordInfo(lines, xml_entities)


def detect_issues(wordinfo: WordInfo, dlc: str, table: Table) -> list[Issue]:
    """CI check of one table of one DLC: every line covers a need of its block, every need is covered once."""
    issues: list[Issue] = []

    seen_lines: set[tuple[str, str]] = set()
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
    dlc, block = get_dlc_and_block(rel_path)
    tag, value = find_element_at_line(REPO_ROOT / rel_path, line)
    return LocatedEntity(dlc, block, tag, value, rel_path, line)


# ---------------------------------------------------------------------------
# CI checks
# ---------------------------------------------------------------------------

def check_line(wordinfo: WordInfo, line: Line) -> Issue | None:
    """A line must cover some need of its own block and DLC."""
    needs = wordinfo.find_needs(line.table, line.key)
    own_needs = [need for need in needs if need.dlc == line.dlc]
    other_dlc_needs = [need for need in needs if need.dlc != line.dlc]
    if any(need.block == line.block for need in own_needs):
        return None

    prefix = f"Actual {line.table} entity `{line.key}`"
    if len(own_needs) > 0:
        return Issue(Severity.WARNING, line.block, line.key,
                     f"{prefix} ({line.block}) matches required entity(es) in another block(s): {format_items(own_needs, False)}")
    if len(other_dlc_needs) > 0:
        return Issue(Severity.WARNING, line.block, line.key,
                     f"{prefix} ({line.block}) is in wrong DLC, it matches required entity(es) in other DLC(s): {format_items(other_dlc_needs, True)}")
    return Issue(Severity.ERROR, line.block, line.key, f"{prefix} does not match any required entity")


def check_need(wordinfo: WordInfo, need: Need) -> Issue | None:
    """A need must be covered by exactly one line of its own DLC."""
    lines = wordinfo.find_lines(need.table, need.text)
    own_lines = [line for line in lines if line.dlc == need.dlc]
    other_dlc_lines = [line for line in lines if line.dlc != need.dlc]

    prefix = f"Required entity `{need.text}` ({need.block})"
    if len(own_lines) > 1:
        return Issue(Severity.INFO, need.block, need.text,
                     f"{prefix} has {len(own_lines)} actual matches in {need.table}: {format_items(own_lines, False)}")
    if len(own_lines) == 1:
        return None
    if len(other_dlc_lines) == 0:
        return Issue(Severity.ERROR, need.block, need.text, f"{prefix} has no actual matches in {need.table}")
    # Otherwise the "wrong DLC" warning is already reported for a line in the other DLC
    if all(is_needed_in_own_dlc(wordinfo, line) for line in other_dlc_lines):
        return Issue(Severity.WARNING, need.block, need.text,
                     f"{prefix} has actual matches in {need.table} of other DLC(s) only: {format_items(other_dlc_lines, True)}")
    return None


def is_needed_in_own_dlc(wordinfo: WordInfo, line: Line) -> bool:
    return any(need.dlc == line.dlc for need in wordinfo.find_needs(line.table, line.key))


def format_items(items: list[Line] | list[Need], include_dlc: bool) -> str:
    """'text' (block[, DLC]), ... sorted."""
    ordered = sorted(items, key=lambda item: (item.dlc, item.block, item.text))
    if include_dlc:
        return ", ".join(f"'{item.text}' ({item.block}, {item.dlc})" for item in ordered)
    return ", ".join(f"'{item.text}' ({item.block})" for item in ordered)


def add_issue(issues: list[Issue], issue: Issue | None) -> None:
    if issue is not None:
        issues.append(issue)


# ---------------------------------------------------------------------------
# Requirements of one entity
# ---------------------------------------------------------------------------


def requirements_for(dlc: str, block: str, tag: str, value: str | None, wordinfo: WordInfo | None = None) -> list[Requirement]:
    """Public method to output requirements for specific XML line"""
    if value is None:
        return [Requirement(kind=RequirementKind.NONE, text=None, status=Status.NOT_ENTITY)]

    if wordinfo is None:
        wordinfo = load_wordinfo()

    text = normalize_entity(value)
    forms = get_entity_forms(block, tag)

    requirements: list[Requirement] = []

    case_lines = wordinfo.find_lines(Table.CASE, text)
    plural_lines = wordinfo.find_lines(Table.PLURAL, text)

    if not has_form(forms, Form.CASE):
        requirements.append(Requirement(RequirementKind.CASE, text, Status.NOT_REQUIRED, case_lines))
    elif any(line.dlc == dlc for line in case_lines):
        requirements.append(Requirement(RequirementKind.CASE, text, Status.OK, case_lines))
    elif len(case_lines) > 0:
        requirements.append(Requirement(RequirementKind.CASE, text, Status.OTHER_DLC, case_lines))
    else:
        requirements.append(Requirement(RequirementKind.CASE, text, Status.MISSING, case_lines))

    if not has_form(forms, Form.PLURAL):
        requirements.append(Requirement(RequirementKind.PLURAL, text, Status.NOT_REQUIRED, plural_lines))
    elif any(line.dlc == dlc for line in plural_lines):
        requirements.append(Requirement(RequirementKind.PLURAL, text, Status.OK, plural_lines))
    elif len(plural_lines) > 0:
        requirements.append(Requirement(RequirementKind.PLURAL, text, Status.OTHER_DLC, plural_lines))
    else:
        requirements.append(Requirement(RequirementKind.PLURAL, text, Status.MISSING, plural_lines))

    if not has_form(forms, Form.PLURAL_CASE):
        requirements.append(Requirement(RequirementKind.CASE_PLURAL, text=None, status=Status.NOT_REQUIRED))
    else:
        plural_text = wordinfo.find_plural_form(text, dlc)
        """The plural form must be declined. Until Plural.txt gives the plural form, the requirement is pending."""
        if plural_text is None:
            requirements.append(Requirement(RequirementKind.CASE_PLURAL, text=None, status=Status.PENDING))
        else:
            case_lines_for_plural = wordinfo.find_lines(Table.CASE, plural_text)

            if not has_form(forms, Form.CASE):
                requirements.append(Requirement(RequirementKind.CASE_PLURAL, plural_text, Status.NOT_REQUIRED, case_lines_for_plural))
            elif any(line.dlc == dlc for line in case_lines_for_plural):
                requirements.append(Requirement(RequirementKind.CASE_PLURAL, plural_text, Status.OK, case_lines_for_plural))
            elif len(case_lines_for_plural) > 0:
                requirements.append(Requirement(RequirementKind.CASE_PLURAL, plural_text, Status.OTHER_DLC, case_lines_for_plural))
            else:
                requirements.append(Requirement(RequirementKind.CASE_PLURAL, plural_text, Status.MISSING, case_lines_for_plural))
                
    return requirements

# ---------------------------------------------------------------------------
# Needs
# ---------------------------------------------------------------------------

def build_needs(xml_entities: list[XmlEntity], plural_lines_by_key: dict[str, list[Line]]) -> list[Need]:
    """Needs of all entities without duplicates. A PLURAL_CASE entity without a Plural line adds no Case need:
    the missing Plural line is reported by the Plural check."""
    needs: list[Need] = []
    for entity in xml_entities:
        if has_form(entity.forms, Form.CASE):
            needs.append(Need(entity.dlc, Table.CASE, entity.block, entity.value))
        if has_form(entity.forms, Form.PLURAL):
            needs.append(Need(entity.dlc, Table.PLURAL, entity.block, entity.value))
        if has_form(entity.forms, Form.PLURAL_CASE):
            plural_form = find_best_plural_form(plural_lines_by_key, entity.value, entity.dlc)
            if plural_form is not None:
                needs.append(Need(entity.dlc, Table.CASE, entity.block, plural_form))

    needsDistinct: list[Need] = []
    seen: set[Need] = set()
    for need in needs:
        if need not in seen:
            seen.add(need)
            needsDistinct.append(need)
    return needsDistinct


def find_best_plural_form(plural_lines_by_key: dict[str, list[Line]], text: str, dlc: str) -> str | None:
    """What Plural lookup returns for the text: the plural form of the longest matching key + the rest of the text.
    For the same key a line of the own DLC wins, then the DLC load order. None if no line covers the text."""
    for candidate in get_lookup_candidates(text):
        lines = plural_lines_by_key.get(candidate, [])
        if len(lines) == 0:
            continue
        chosen = next((line for line in lines if line.dlc == dlc), lines[0])
        if len(chosen.forms) < 2:
            raise WordInfoError(f"{dlc_path(chosen.dlc, 'WordInfo', 'Plural.txt')}:{chosen.line_no}: в строке нет формы множественного числа")
        return normalize_entity(chosen.forms[1] + text[len(candidate):])
    return None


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


# ---------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------

def read_dictionary_lines(dlc: str, table: Table) -> list[Line]:
    """A missing file has no lines. Lines before the first header belong to the "Undefined" block."""
    result: list[Line] = []
    path = dlc_path(dlc, "WordInfo", table.value + ".txt")
    if not os.path.isfile(path):
        return result

    block = UNDEFINED_BLOCK_NAME
    with open(path, encoding="utf-8-sig") as file:
        for line_no, raw_line in enumerate(file, start=1):
            text = raw_line.strip()
            if text.startswith(BLOCK_HEADER_PREFIX):
                block = text.removeprefix(BLOCK_HEADER_PREFIX)
            elif text != "":
                forms = [form.strip() for form in text.split(";")]
                result.append(Line(dlc, table, block, forms[0].lower(), forms, line_no))
    return result


def read_xml_entities(dlc: str) -> list[XmlEntity]:
    """Elements that need some forms, from the folders that some rule refers to (each file is parsed once)."""
    result: list[XmlEntity] = []
    for block in get_rule_blocks():
        folder = dlc_path(dlc, "Keyed") if block == KEYED_BLOCK else dlc_path(dlc, "DefInjected", block)
        for xml_file in get_xml_file_paths(folder):
            for element in ET.parse(xml_file).iter():
                if element.text is None:
                    continue
                forms = get_entity_forms(block, element.tag)
                if forms != Form.NONE:
                    result.append(XmlEntity(dlc, block, element.tag, normalize_entity(element.text), forms))
    return result


def get_entity_forms(block: str, tag: str) -> Form:
    """Union of the forms of all rules matching the tag."""
    forms = Form.NONE
    for rule in ENTITY_RULES:
        if rule.matches(block, tag):
            forms = forms | rule.forms
    return forms


def has_form(forms: Form, form: Form) -> bool:
    return (forms & form) == form


def get_rule_blocks() -> list[str]:
    result: list[str] = []
    for rule in ENTITY_RULES:
        if rule.block not in result:
            result.append(rule.block)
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


def get_dlc_and_block(rel_path: str) -> tuple[str, str]:
    """<DLC>/DefInjected/<Type>/....xml -> (DLC, Type); <DLC>/Keyed/....xml -> (DLC, Keyed)."""
    parts = Path(rel_path).parts
    if len(parts) >= 3 and parts[-1].lower().endswith(".xml"):
        for dlc in DLC_DIR_NAMES:
            if dlc.lower() == parts[0].lower():
                if len(parts) >= 4 and parts[1].lower() == "definjected":
                    return dlc, parts[2]
                if parts[1].lower() == "keyed":
                    return dlc, KEYED_BLOCK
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
            text = element.text or ""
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
