"""WordInfo dictionaries (Case.txt / Plural.txt): which entities are required and which dictionary lines cover them.

Terms:
    actual key      - the first form of a dictionary line (lowercase): what the game looks up
    required entity - a translated string (lowercase) that must be covered by a dictionary line
    table           - Case or Plural; "TableState" is one table of one DLC: its dictionary + required entities

A dictionary line covers an entity if its key is the entity itself or one of its prefixes ending at a word
boundary (see get_lookup_candidates, the logic of LanguageWorker_Russian.TryLookUp).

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
TABLE_CASE_PLURAL = "Case (мн. ч.)"


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

class WordInfoError(Exception):
    """An error with a message meant for a translator."""


@dataclass
class EntitiesGroup:
    name: str
    entities: set[str]


@dataclass
class DictionaryEntry:
    """One line of Case.txt / Plural.txt."""
    group: str
    key: str            # forms[0] in lowercase, like LanguageWordInfo
    forms: list[str]
    line_no: int        # 1-based


@dataclass
class DictionaryBlock:
    """Lines under one "// Group" header. The same group name may occur in several blocks."""
    name: str
    entries: list[DictionaryEntry]


class WordInfoDictionary:
    """A parsed Case.txt or Plural.txt."""

    def __init__(self, path: str, blocks: list[DictionaryBlock]):
        self.path: str = path
        self.blocks: list[DictionaryBlock] = blocks
        self.entries_by_key: dict[str, DictionaryEntry] = {}
        for block in blocks:
            for entry in block.entries:
                if entry.key not in self.entries_by_key:
                    self.entries_by_key[entry.key] = entry

    def get_key_groups(self) -> list[EntitiesGroup]:
        """For every block: the set of its keys."""
        result: list[EntitiesGroup] = []
        for block in self.blocks:
            group = EntitiesGroup(block.name, set())
            for entry in block.entries:
                group.entities.add(entry.key)
            result.append(group)
        return result

    def find_entry(self, key: str) -> DictionaryEntry | None:
        """The first line with this key."""
        if key in self.entries_by_key:
            return self.entries_by_key[key]
        return None


class TableState:
    """One table (Case or Plural) of one DLC: what the dictionary has and what is required."""

    def __init__(self, dlc_name: str, table: str, dictionary: WordInfoDictionary, required_groups: list[EntitiesGroup]):
        self.dlc_name: str = dlc_name
        self.table: str = table
        self.dictionary: WordInfoDictionary = dictionary
        self.actual_groups: list[EntitiesGroup] = dictionary.get_key_groups()
        self.required_groups: list[EntitiesGroup] = required_groups
        self._required_index: dict[str, list[Match]] | None = None

    def get_required_index(self) -> dict[str, list[Match]]:
        """Lookup candidate -> required entities that have this candidate. Built on first use."""
        if self._required_index is None:
            self._required_index = build_required_index(self)
        return self._required_index


@dataclass
class XmlEntity:
    """A translated string that needs some dictionary forms."""
    group: str
    tag: str
    value: str          # normalized
    forms: Form


class DlcXml:
    """Translation XML of one DLC, as far as the rules are concerned."""

    def __init__(self, entities: list[XmlEntity], tags_by_group: dict[str, set[str]]):
        self.entities: list[XmlEntity] = entities
        self.tags_by_group: dict[str, set[str]] = tags_by_group

    def get_group_tags(self, group: str) -> set[str]:
        if group in self.tags_by_group:
            return self.tags_by_group[group]
        return set()


@dataclass
class DlcSources:
    """Everything read from the files of one DLC."""
    name: str
    case_dictionary: WordInfoDictionary
    plural_dictionary: WordInfoDictionary
    xml: DlcXml


@dataclass
class DlcWordInfo:
    name: str
    plural: TableState
    case: TableState
    xml: DlcXml
    plural_dictionaries: list[WordInfoDictionary]   # where to look for plural forms: own DLC first, then the others


@dataclass
class Match:
    dlc: str
    group: str
    text: str       # the matched actual key or required entity
    exact: bool     # False - the match is by a prefix only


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
    OK = "OK"                   # matched in its own DLC
    OTHER_DLC = "OTHER_DLC"     # matched in other DLCs only (CI WARNING)
    MISSING = "MISSING"         # no matches (CI ERROR)
    PENDING = "PENDING"         # the plural form is unknown until there is a Plural line
    NOT_ENTITY = "NOT_ENTITY"   # a list field (<li>)


@dataclass
class Requirement:
    table: str
    entity: str | None
    required: bool
    status: Status
    matches: list[Match] = field(default_factory=list)


@dataclass
class LocatedEntity:
    dlc: str
    group: str          # def type or KEYED_GROUP
    tag: str
    value: str | None   # None - a list field (<li>), cannot be an entity
    file: str           # path relative to the repository root
    line: int


# ---------------------------------------------------------------------------
# Public API: loading
# ---------------------------------------------------------------------------

def load_all_dlcs() -> dict[str, DlcWordInfo]:
    """Reads the files of all DLCs first: a plural form may come from Plural.txt of another DLC."""
    sources: list[DlcSources] = []
    for dlc_name in DLC_DIR_NAMES:
        sources.append(read_dlc_sources(dlc_name))

    result: dict[str, DlcWordInfo] = {}
    for dlc_sources in sources:
        result[dlc_sources.name] = build_dlc_wordinfo(dlc_sources, sources)
    return result


def read_dlc_sources(dlc_name: str) -> DlcSources:
    return DlcSources(
        name=dlc_name,
        case_dictionary=read_dictionary(dlc_case_path(dlc_name)),
        plural_dictionary=read_dictionary(dlc_plural_path(dlc_name)),
        xml=read_dlc_xml(dlc_name),
    )


def build_dlc_wordinfo(dlc_sources: DlcSources, all_sources: list[DlcSources]) -> DlcWordInfo:
    entities = dlc_sources.xml.entities
    plural_dictionaries = get_plural_dictionaries(dlc_sources.name, all_sources)

    plural_required = select_required_groups(entities, Form.PLURAL)
    case_required = merge_groups(select_required_groups(entities, Form.CASE), select_plural_case_groups(entities, plural_dictionaries))

    return DlcWordInfo(
        name=dlc_sources.name,
        plural=TableState(dlc_sources.name, TABLE_PLURAL, dlc_sources.plural_dictionary, plural_required),
        case=TableState(dlc_sources.name, TABLE_CASE, dlc_sources.case_dictionary, case_required),
        xml=dlc_sources.xml,
        plural_dictionaries=plural_dictionaries,
    )


def get_plural_dictionaries(own_dlc: str, all_sources: list[DlcSources]) -> list[WordInfoDictionary]:
    """Own DLC first, then the others in load order."""
    result: list[WordInfoDictionary] = []
    for dlc_sources in all_sources:
        if dlc_sources.name == own_dlc:
            result.append(dlc_sources.plural_dictionary)
    for dlc_sources in all_sources:
        if dlc_sources.name != own_dlc:
            result.append(dlc_sources.plural_dictionary)
    return result


# ---------------------------------------------------------------------------
# Public API: CI check of a whole table
# ---------------------------------------------------------------------------

def detect_all_issues(state: TableState, other_states: list[TableState]) -> list[Issue]:
    issues: list[Issue] = []

    for group in state.actual_groups:
        for key in sorted(group.entities):
            issue = check_actual_key(key, group.name, state, other_states)
            if issue is not None:
                issues.append(issue)

    for group in state.required_groups:
        for entity in sorted(group.entities):
            issue = check_required_entity(entity, group.name, state, other_states)
            if issue is not None:
                issues.append(issue)

    return issues


# ---------------------------------------------------------------------------
# Public API: one entity
# ---------------------------------------------------------------------------

def locate_entity(path: str, line: int) -> LocatedEntity:
    rel_path = get_repo_relative_path(path)
    dlc, group = get_dlc_and_group(rel_path)
    finder = ElementAtLineFinder(line)
    tag, value = finder.find(REPO_ROOT / rel_path)
    return LocatedEntity(dlc, group, tag, value, rel_path, line)


def requirements_for(dlc: str, group: str, tag: str, value: str | None, dlcs: dict[str, DlcWordInfo] | None = None) -> list[Requirement]:
    if value is None:
        return [Requirement(table="—", entity=None, required=False, status=Status.NOT_ENTITY)]

    if dlcs is None:
        dlcs = load_all_dlcs()

    entity = normalize_entity(value)
    forms = get_entity_forms(group, tag, dlcs[dlc].xml.get_group_tags(group))
    case_states = get_case_states(dlcs)
    plural_states = get_plural_states(dlcs)

    return [
        build_requirement(TABLE_CASE, entity, has_form(forms, Form.CASE), dlc, case_states),
        build_requirement(TABLE_PLURAL, entity, has_form(forms, Form.PLURAL), dlc, plural_states),
        build_plural_case_requirement(entity, has_form(forms, Form.PLURAL_CASE), dlc, dlcs, case_states),
    ]


# ---------------------------------------------------------------------------
# CI checks of single keys and entities
# ---------------------------------------------------------------------------

def check_actual_key(key: str, group_name: str, state: TableState, other_states: list[TableState]) -> Issue | None:
    """A dictionary line must cover some required entity of its own group and DLC."""
    matches = find_required_matches(key, state)
    for match in matches:
        if match.group == group_name:
            return None

    table = state.table
    if len(matches) > 0:
        return Issue(Severity.WARNING, group_name, key,
                     f"Actual {table} entity `{key}` ({group_name}) matches required entity(es) in another group(s): {format_matches(matches, False)}")

    other_dlc_matches: list[Match] = []
    for other_state in other_states:
        other_dlc_matches.extend(find_required_matches(key, other_state))

    if len(other_dlc_matches) > 0:
        return Issue(Severity.WARNING, group_name, key,
                     f"Actual {table} entity `{key}` ({group_name}) is in wrong DLC, it matches required entity(es) in other DLC(s): {format_matches(other_dlc_matches, True)}")

    return Issue(Severity.ERROR, group_name, key, f"Actual {table} entity `{key}` does not match any required entity")


def check_required_entity(entity: str, group_name: str, state: TableState, other_states: list[TableState]) -> Issue | None:
    """A required entity must be covered by exactly one dictionary line of its own DLC."""
    table = state.table
    own_matches = find_actual_matches(entity, state)

    if len(own_matches) > 1:
        return Issue(Severity.INFO, group_name, entity,
                     f"Required entity `{entity}` ({group_name}) has {len(own_matches)} actual matches in {table}: {format_matches(own_matches, False)}")
    if len(own_matches) == 1:
        return None

    other_dlc_matches: list[Match] = []
    all_required_there = True   # otherwise the "wrong DLC" warning is already reported for the actual key in the other DLC
    for other_state in other_states:
        for match in find_actual_matches(entity, other_state):
            other_dlc_matches.append(match)
            if len(find_required_matches(match.text, other_state)) == 0:
                all_required_there = False

    if len(other_dlc_matches) == 0:
        return Issue(Severity.ERROR, group_name, entity, f"Required entity `{entity}` ({group_name}) has no actual matches in {table}")
    if all_required_there:
        return Issue(Severity.WARNING, group_name, entity,
                     f"Required entity `{entity}` ({group_name}) has actual matches in {table} of other DLC(s) only: {format_matches(other_dlc_matches, True)}")
    return None


def format_matches(matches: list[Match], include_dlc: bool) -> str:
    ordered = sorted(matches, key=lambda match: (match.dlc, match.group, match.text))
    parts: list[str] = []
    for match in ordered:
        if include_dlc:
            parts.append(f"'{match.text}' ({match.group}, {match.dlc})")
        else:
            parts.append(f"'{match.text}' ({match.group})")
    return ", ".join(parts)


# ---------------------------------------------------------------------------
# Requirements of one entity
# ---------------------------------------------------------------------------

def build_plural_case_requirement(entity: str, required: bool, own_dlc: str, dlcs: dict[str, DlcWordInfo], case_states: list[TableState]) -> Requirement:
    """The plural form of the entity must be declined. Until Plural.txt gives the plural form, the requirement is pending."""
    if not required:
        return Requirement(TABLE_CASE_PLURAL, entity=None, required=False, status=Status.NOT_REQUIRED)

    plural_form = find_plural_form(entity, dlcs[own_dlc].plural_dictionaries)
    if plural_form is None:
        return Requirement(TABLE_CASE_PLURAL, entity=None, required=True, status=Status.PENDING)
    return build_requirement(TABLE_CASE_PLURAL, plural_form, True, own_dlc, case_states)


def build_requirement(table: str, entity: str, required: bool, own_dlc: str, states: list[TableState]) -> Requirement:
    matches: list[Match] = []
    for state in states:
        matches.extend(find_actual_matches(entity, state))

    status = Status.NOT_REQUIRED
    if required:
        status = Status.MISSING
        for match in matches:
            status = Status.OTHER_DLC
            if match.dlc == own_dlc:
                status = Status.OK
                break

    return Requirement(table, entity, required, status, matches)


def get_case_states(dlcs: dict[str, DlcWordInfo]) -> list[TableState]:
    result: list[TableState] = []
    for dlc in dlcs.values():
        result.append(dlc.case)
    return result


def get_plural_states(dlcs: dict[str, DlcWordInfo]) -> list[TableState]:
    result: list[TableState] = []
    for dlc in dlcs.values():
        result.append(dlc.plural)
    return result


# ---------------------------------------------------------------------------
# Matching dictionary keys and required entities
# ---------------------------------------------------------------------------

def find_actual_matches(entity: str, state: TableState) -> list[Match]:
    """Dictionary keys that cover the entity: at most one per dictionary block, in file order."""
    result: list[Match] = []
    for group in state.actual_groups:
        key = find_key(group.entities, entity)
        if key is not None:
            result.append(Match(state.dlc_name, group.name, key, key == entity))
    return result


def find_required_matches(key: str, state: TableState) -> list[Match]:
    """Required entities covered by the dictionary key."""
    index = state.get_required_index()
    if key in index:
        return list(index[key])
    return []


def build_required_index(state: TableState) -> dict[str, list[Match]]:
    index: dict[str, list[Match]] = {}
    for group in state.required_groups:
        for entity in sorted(group.entities):
            for candidate in get_lookup_candidates(entity):
                if candidate not in index:
                    index[candidate] = []
                index[candidate].append(Match(state.dlc_name, group.name, entity, candidate == entity))
    return index


def find_key(keys: set[str], entity: str) -> str | None:
    for candidate in get_lookup_candidates(entity):
        if candidate in keys:
            return candidate
    return None


def find_plural_form(entity: str, plural_dictionaries: list[WordInfoDictionary]) -> str | None:
    """What Plural lookup returns for the entity (like TryLookUp: the form of the longest matching key + the rest
    of the entity), or None if no line covers it. Dictionaries are searched in the given order for each key."""
    for candidate in get_lookup_candidates(entity):
        for dictionary in plural_dictionaries:
            entry = dictionary.find_entry(candidate)
            if entry is not None:
                if len(entry.forms) < 2:
                    raise WordInfoError(f"{dictionary.path}:{entry.line_no}: в строке нет формы множественного числа")
                rest = entity[len(candidate):]
                return normalize_entity(entry.forms[1] + rest)
    return None


def get_lookup_candidates(entity: str) -> list[str]:
    """The entity and its prefixes ending before a space, longest first. Logic from LanguageWorker_Russian.TryLookUp."""
    result: list[str] = []
    length = len(entity)
    while length > 0:
        result.append(entity[:length])
        length = entity.rfind(" ", 0, length)
    return result


def normalize_entity(text: str) -> str:
    """Like LanguageWorker_Russian.TryLookUp: key.ToLower().Trim()."""
    return text.lower().strip()


# ---------------------------------------------------------------------------
# Required entities from translation XML
# ---------------------------------------------------------------------------

def select_required_groups(xml_entities: list[XmlEntity], form: Form) -> list[EntitiesGroup]:
    """Values of the entities that need the form, grouped by def type (or Keyed)."""
    groups = create_groups_for_form(form)
    for xml_entity in xml_entities:
        if has_form(xml_entity.forms, form):
            groups[xml_entity.group].entities.add(xml_entity.value)
    return list(groups.values())


def select_plural_case_groups(xml_entities: list[XmlEntity], plural_dictionaries: list[WordInfoDictionary]) -> list[EntitiesGroup]:
    """Plural forms of the entities that need PLURAL_CASE. An entity without a Plural line adds nothing:
    the missing Plural line is reported by the Plural check."""
    groups = create_groups_for_form(Form.PLURAL_CASE)
    for xml_entity in xml_entities:
        if has_form(xml_entity.forms, Form.PLURAL_CASE):
            plural_form = find_plural_form(xml_entity.value, plural_dictionaries)
            if plural_form is not None:
                groups[xml_entity.group].entities.add(plural_form)
    return list(groups.values())


def create_groups_for_form(form: Form) -> dict[str, EntitiesGroup]:
    """An empty group for every def type (or Keyed) that has a rule with the form, in rule order."""
    groups: dict[str, EntitiesGroup] = {}
    for rule in ENTITY_RULES:
        if has_form(rule.forms, form) and rule.group not in groups:
            groups[rule.group] = EntitiesGroup(rule.group, set())
    return groups


def read_dlc_xml(dlc_name: str) -> DlcXml:
    """Elements of the folders that some rule refers to (each file is parsed once).

    Two passes: a rule may depend on other tags of the same group (EntityRule.explicit_plural_suffix).
    """
    elements: list[XmlEntity] = []
    tags_by_group: dict[str, set[str]] = {}

    for group in get_rule_groups():
        group_tags: set[str] = set()
        tags_by_group[group] = group_tags
        for xml_file in get_xml_file_paths(get_group_folder(dlc_name, group)):
            tree = ET.parse(xml_file)
            for element in tree.iter():
                group_tags.add(element.tag)
                if element.text is not None:
                    elements.append(XmlEntity(group, element.tag, normalize_entity(element.text), Form.NONE))

    entities: list[XmlEntity] = []
    for element in elements:
        element.forms = get_entity_forms(element.group, element.tag, tags_by_group[element.group])
        if element.forms != Form.NONE:
            entities.append(element)

    return DlcXml(entities, tags_by_group)


def get_entity_forms(group: str, tag: str, group_tags: set[str]) -> Form:
    """Union of the forms of all rules matching the tag."""
    forms = Form.NONE
    for rule in ENTITY_RULES:
        if rule.matches(group, tag):
            forms = forms | rule.get_forms(tag, group_tags)
    return forms


def has_form(forms: Form, form: Form) -> bool:
    return (forms & form) == form


def get_rule_groups() -> list[str]:
    result: list[str] = []
    for rule in ENTITY_RULES:
        if rule.group not in result:
            result.append(rule.group)
    return result


def get_group_folder(dlc_name: str, group: str) -> str:
    if group == KEYED_GROUP:
        return dlc_keyed_path(dlc_name)
    return os.path.join(dlc_definjected_path(dlc_name), group)


def merge_groups(groups_left: list[EntitiesGroup], groups_right: list[EntitiesGroup]) -> list[EntitiesGroup]:
    """Union of groups with the same name, in the order of first appearance."""
    merged: dict[str, EntitiesGroup] = {}
    for group in groups_left + groups_right:
        if group.name not in merged:
            merged[group.name] = EntitiesGroup(group.name, set())
        merged[group.name].entities.update(group.entities)
    return list(merged.values())


# ---------------------------------------------------------------------------
# Dictionary files
# ---------------------------------------------------------------------------

def read_dictionary(path: str) -> WordInfoDictionary:
    """A missing file is an empty dictionary. Lines before the first header go to the "Undefined" block."""
    blocks: list[DictionaryBlock] = []
    if not os.path.isfile(path):
        return WordInfoDictionary(path, blocks)

    current = DictionaryBlock(UNDEFINED_GROUP_NAME, [])
    blocks.append(current)

    with open(path, encoding="utf-8-sig") as file:
        line_no = 0
        for raw_line in file.readlines():
            line_no += 1
            line = raw_line.strip()
            if line.startswith(GROUP_HEADER_PREFIX):
                current = DictionaryBlock(line.removeprefix(GROUP_HEADER_PREFIX), [])
                blocks.append(current)
            elif line != "":
                current.entries.append(parse_dictionary_line(line, current.name, line_no))

    return WordInfoDictionary(path, blocks)


def parse_dictionary_line(line: str, group: str, line_no: int) -> DictionaryEntry:
    forms: list[str] = []
    for form in line.split(";"):
        forms.append(form.strip())
    return DictionaryEntry(group, forms[0].lower(), forms, line_no)


# ---------------------------------------------------------------------------
# Locating an entity by file and line
# ---------------------------------------------------------------------------

def get_repo_relative_path(path: str) -> str:
    if os.path.isabs(path):
        abs_path = os.path.abspath(path)
    else:
        abs_path = os.path.abspath(REPO_ROOT / path)

    root = str(REPO_ROOT)
    if os.path.normcase(os.path.commonpath([abs_path, root])) != os.path.normcase(root):
        raise WordInfoError(f"Файл не из репозитория локализации: {path}")
    if not os.path.isfile(abs_path):
        raise WordInfoError(f"Файл не найден: {path}")
    return os.path.relpath(abs_path, root)


def get_dlc_and_group(rel_path: str) -> tuple[str, str]:
    """<DLC>/DefInjected/<Type>/....xml -> (DLC, Type); <DLC>/Keyed/....xml -> (DLC, Keyed)."""
    parts = Path(rel_path).parts
    dlc = find_dlc_name(parts[0]) if len(parts) > 0 else None
    if dlc is not None and parts[-1].lower().endswith(".xml"):
        if len(parts) >= 4 and parts[1].lower() == "definjected":
            return dlc, parts[2]
        if len(parts) >= 3 and parts[1].lower() == "keyed":
            return dlc, KEYED_GROUP
    raise WordInfoError(f"Файл не из <DLC>/DefInjected/<Тип>/ или <DLC>/Keyed/: {rel_path}")


def find_dlc_name(folder: str) -> str | None:
    for dlc_name in DLC_DIR_NAMES:
        if dlc_name.lower() == folder.lower():
            return dlc_name
    return None


class ElementAtLineFinder:
    """Finds the direct child of the XML root that contains the given line: its tag and text.

    The text is the one before the first child element (like ElementTree elem.text).
    For an element with children and no own text (a list field) the value is None.
    """

    def __init__(self, line: int):
        self.line: int = line
        self.depth: int = 0
        self.tag: str | None = None
        self.start_line: int = 0
        self.text_parts: list[str] = []
        self.has_children: bool = False
        self.found: tuple[str, str | None] | None = None
        self.parser = xml.parsers.expat.ParserCreate()
        self.parser.StartElementHandler = self.on_start
        self.parser.EndElementHandler = self.on_end
        self.parser.CharacterDataHandler = self.on_text

    def find(self, abs_path: Path) -> tuple[str, str | None]:
        try:
            with open(abs_path, "rb") as file:
                self.parser.ParseFile(file)
        except xml.parsers.expat.ExpatError as error:
            raise WordInfoError(f"Не удалось разобрать XML {abs_path}: {error}")

        if self.found is None:
            raise WordInfoError(f"На строке {self.line} нет тега. Поставьте курсор на строку с тегом.")
        return self.found

    def on_start(self, tag: str, attributes: dict[str, str]) -> None:
        self.depth += 1
        if self.depth == 2:
            self.tag = tag
            self.start_line = self.parser.CurrentLineNumber
            self.text_parts = []
            self.has_children = False
        elif self.depth > 2 and self.tag is not None:
            self.has_children = True

    def on_end(self, tag: str) -> None:
        if self.depth == 2 and self.tag is not None:
            end_line = self.parser.CurrentLineNumber
            if self.found is None and self.start_line <= self.line <= end_line:
                text = "".join(self.text_parts)
                value: str | None = text
                if self.has_children and text.strip() == "":
                    value = None
                self.found = (self.tag, value)
            self.tag = None
        self.depth -= 1

    def on_text(self, data: str) -> None:
        if self.depth == 2 and self.tag is not None and not self.has_children:
            self.text_parts.append(data)


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def dlc_case_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, "WordInfo", "Case.txt")


def dlc_plural_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, "WordInfo", "Plural.txt")


def dlc_definjected_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, "DefInjected")


def dlc_keyed_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, "Keyed")
