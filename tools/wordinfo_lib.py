"""Логика словарей WordInfo (Case.txt / Plural.txt): какие сущности обязательны и чем они покрыты.

Используется CI-проверкой check_wordinfo.py и утилитами пополнения словарей.
Функции с относительными путями рассчитаны на запуск из корня репозитория.
"""
from collections.abc import Iterator
import os
import re
import xml.etree.ElementTree as ET
import xml.parsers.expat
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from re import Pattern
from helpers import get_xml_file_paths, DLC_DIR_NAMES


REPO_ROOT = Path(__file__).resolve().parent.parent

GROUP_HEADER_PREFIX = '// '

UNDEFINED_GROUP_NAME = "Undefined"

@dataclass
class EntityPattern:
    group: str
    tag_pattern: Pattern[str]

main_label_pattern = re.compile(r"^\w+\.label$") # excluding debug defs

CASE_ENTITY_PATTERNS = [
    EntityPattern("AbilityDef", re.compile(r"\.(label|verbProperties\.label)$")), # Keyed: CannotUseAbility, UsingVerb, UsingVerbNoTarget, AbilityReadyText, AbilityNeurotrainerUsed, PsycastNeurotrainerUseLabel, PsycastNeurotrainerAbilityAlreadyLearned, {ABILITY} in PsylinkTooLowForGainAbility and AbilityIdeoConvertBreakdownUsingAbility
    EntityPattern("BodyDef", re.compile(r"\.customLabel$")),            # Body part: {1} in HediffDef.labelNounPretty, Keyed MissingPartWithLabel, {2} in IncidentDef Disease_OrganDecay.letterText
    EntityPattern("BodyPartDef", re.compile(r"\.(label)$")),            # Same as BodyDef.customLabel above
    EntityPattern("ChemicalDef", main_label_pattern),     # Keyed: LetterDrugBinge, LetterLabelDrugBinge, LetterNewlyAddicted, LetterLabelNewlyAddicted, DrugEffectMultiplier, AddictionChanceFactor and neighbouring Gene*/Overdose*/Tolerance* keys, GeneDefChemicalNeedDurationDesc, {CHEMICAL_label} in ChemicalDependency
    EntityPattern("DamageDef", main_label_pattern),       # Keyed: {DAMAGE_label} in DamageFactor, DamageFactorWeakness, DamageFactorResistance
    # pawnsPlural: {2} in FactionDef.messageDefendersAttacking, Keyed AlertHostilesWakingUpDesc, AlertNoBabyFeederDesc, CaravanDemand, LetterBossgroupArrived, MessageAnimalIsVeneratedForAllColonists, NoColonistWithSkillTip etc., rules [asker_faction_pawnsPlural]/[enemyFaction_pawnsPlural] in QuestScriptDef;
    # pawnSingular: Keyed CommandBedSetOwnerDesc, RemainX, LetterChildLegalStatus;
    # royalFavorLabel: Keyed {FACTION_royalFavorLabel}/{FAVOR} (AcceptRoyalFavorDesc, NotEnoughFavor, ReturnAllPermits_*...), Reward_RoyalFavor, RoyalFavorTip, rules [*_royalFavorLabel];
    # leaderTitle(Female): rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)
    EntityPattern("FactionDef", re.compile(r"\.(pawnsPlural|pawnSingular|royalFavorLabel|leaderTitle|leaderTitleFemale)$")),
    EntityPattern("GameConditionDef", main_label_pattern),     # Keyed: StatsReport_MultiplierFor (noxious haze, drought, toxic fallout)
    EntityPattern("GeneDef", main_label_pattern),              # Keyed: MessageGeneMissingPrerequisite
    EntityPattern("HediffDef", re.compile(r"^\w+\.(label|overrideLabel)$")),   # Keyed: AlreadyHasHediff, RemovePart, HealingHealHediff, LetterDisease_Blocked, {HEDIFF} in MessageSuccessfullyRemovedHediff, {IMPLANT} in RoyalImplantIllegalUseWarning, StatsReport_MultiplierFor (shambler corpse)
    EntityPattern("HediffDef", re.compile(r"\.comps\.\w+\.permanentLabel$")),                 # same as above
    EntityPattern("HediffDef", re.compile(r"\.labelNoun$")),    # Rule [CULPRITHEDIFF_labelNoun] in RulePackDef Transition_Died/Transition_Downed (RulePacks_Transitions.xml)
    EntityPattern("HediffDef", re.compile(r"\.tools\.\w+\.label$")),    # Attack "tool" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs
    EntityPattern("IssueDef", main_label_pattern),                      # Keyed: {PRECEPT} in MessageRitualMissingTarget, MessageBuildingMissingRitual
    EntityPattern("MapGeneratorDef", main_label_pattern),               # Keyed: CannotUseReason_PocketMap, CommandViewPocketMapLabel, CommandViewPocketMapDesc, ExitPortal
    # label: Keyed {MEME} in CannotRemoveMemeRequired(Player); worshipRoomLabel: rule [altarRoomLabel] (RulePacks_Ideo_Description.xml), Keyed CleanRoom;
    # member (follower name): no lookup currently, but possible to add it
    EntityPattern("MemeDef", re.compile(r"\.(label|worshipRoomLabel|member)$")),
    EntityPattern("MutantDef", re.compile(r"\.(label|labelNoLocation)$")),    # label: Keyed {KINDLABEL} in PawnCount, {0} in SourceToolLabel; tools.*.labelNoLocation: no lookup found, check if can be used for combat logs
    EntityPattern("OrderedTakeGroupDef", main_label_pattern),    # Keyed: {1_plural} in MaxPickUpAllowed (the plural form is declined)
    EntityPattern("PawnCapacityDef", re.compile(r"\.(label|labelDrones|labelMechanoids|labelAnomalyEntity)$")),    # label: Keyed RequiredCapacity; labelDrones/labelMechanoids/labelAnomalyEntity: can use for combat logs
    # Keyed: PawnsKilled, PawnCount, MechCarrierRelease, MechCarrierDesc, AlertWarqueenHasLowResources, Summon/CannotSummon and many others...
    # DefInjected IncidentDef HerdMigration.letterText; rules [lodgersPawnKind_label(Plural)]; plus any {X_labelShort} of unnamed animals
    EntityPattern("PawnKindDef", re.compile(r"\.(label|labelMale|labelFemale|labelPlural|labelMalePlural|labelFemalePlural)$")),
    EntityPattern("PlanetLayerDef", main_label_pattern),                # Keyed: {LAYER}/{LAYER_label} in QuestRequiredLayer, CannotPerformPlanetLayer, ThisWillNotAffectLayer, CannotAcceptQuestFromLayer, CantStartRitualLayer, WorldSelectLayer, TransportPodDestinationNoPath; CannotFunctionOnLayer
    EntityPattern("PreceptDef", re.compile(r"IdeoRole_.*?\.label$")),   # Ideology leader title: rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)
    EntityPattern("RoomRoleDef", main_label_pattern),                   # Keyed: CleanRoom, NotInRoomRole; rule [altarRoomLabel] (worship room)
    EntityPattern("RoyalTitleDef", re.compile(r"\.(label|labelFemale)$")),    # Keyed: {TITLE} in LetterGainedRoyalTitle, Reward_Title, PsycastIsIllegal, RequestChangeRoyalHeir, QuestThroneRoomRequirementsUnsatisfied...
    EntityPattern("ScenarioDef", re.compile(r"\.(xenotypeCounts|mutantCounts)\.\d+\.description$")),    # The scenario's xenotypeCounts/mutantCounts description is substituted into {KINDLABEL} of the PawnCount key
    EntityPattern("SitePartDef", main_label_pattern),       # Keyed: ApproachSite, ApproachingSite, {CAMP_label} in MessageCampDetected; DefInjected SitePartDef.approachOrderString/approachingReportString
    EntityPattern("SkillDef", main_label_pattern),          # Keyed: PassionModAdd, PassionModDrop, {SKILL} in DeathrestLostSkill; DefInjected GeneTemplateDef Aptitude*.description
    EntityPattern("StyleCategoryDef", main_label_pattern),  # Keyed: OverriddenByStyle
    EntityPattern("TerrainDef", main_label_pattern),        # Keyed: MessageCannotBePlacedOn
    EntityPattern("ThingDef", main_label_pattern),          # The most common entity: Keyed RecipeMake, RemoveSliderText, CorpseLabel, MeatLabel, {0} in SourceToolLabel, {AMMO_label} in Reload*, and many others
    EntityPattern("ThingDef", re.compile(r"\.meatLabel$")), # Label of generated meat: declined in the same places as ThingDef.label (recipes, {TargetA}, FloatMenu etc.)
    EntityPattern("ThingDef", re.compile(r"\.comps\.\w+\.chargeNoun$")),                 # Keyed: {CHARGENOUN} in Stat_Thing_ReloadPerCharge_Name/_Desc
    EntityPattern("ThingDef", re.compile(r"\.comps\.CompBiosculpterPod_\w+\.label$")),   # Biosculpter cycle: {CYCLE} in Biosculpter*Message, BiosculpterPodCycleStandby, OnCompletionOfCycle, BiosculpterNoCoditionsToHeal; {0} in BiosculpterPodCycleCommand, BiosculpterCannotStartCycle, EnterBiosculpterPod
    EntityPattern("ThingDef", re.compile(r"\.tools\.\w+\.label$")),                      # Attack "tool" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs, can add lookup there
    EntityPattern("ToolCapacityDef", main_label_pattern),                                # No lookup currently. Can add it for combat logs
    EntityPattern("WeaponTraitDef", re.compile(r"\.abilityProps\.chargeNoun$")),         # Keyed: {CHARGENOUN} in Stat_Thing_ReloadPerCharge_Name/_Desc (same as ThingDef chargeNoun)
    EntityPattern("WorldObjectDef", main_label_pattern),                                 # Keyed: VisitEscapeShip, VisitPeaceTalks, CaravanVisiting, LetterCaravanEnteredMap ({1_definite}), LetterLabelCaravanEnteredMap, GiveToCaravan
    EntityPattern("XenotypeDef", main_label_pattern),                                    # Keyed: {KINDLABEL} in PawnCount
    EntityPattern("Keyed", re.compile(r"^Animal$")),                          # Keyed: CommandBedSetOwnerDesc (bed for an animal)
    EntityPattern("Keyed", re.compile(r"^CaravanLeaderCaravanName$")),        # Keyed: GiveToCaravan (caravan name "Name's caravan")
    EntityPattern("Keyed", re.compile(r"^NamedXenogerm$")),                   # Keyed: InspectGenesDesc ({0_labelShort} of a xenogerm)
    EntityPattern("Keyed", re.compile(r"^(GenepackPlural|XenotypeName)$")),   # Keyed: CannotSaveXenogermTemplate
    EntityPattern("Keyed", re.compile(r"^(Slave|Colonist)$")),                # Keyed: RemainX, LetterChildLegalStatus ({0_legalStatus})
    EntityPattern("Keyed", re.compile(r"^AreaLower$")),                       # Keyed: {1} in CannotGenericWork, PrioritizeGeneric, UsingVerb; DefInjected JobDef.reportString ({TargetA} when the target is a cell)
    EntityPattern("Keyed", re.compile(r"^Quadrum(Aprimay|Jugust|Septober|Decembary)$")),    # Keyed: {1} in DateReadout, FullDate, SeasonFullDate (Dates.xml)
    EntityPattern("Keyed", re.compile(r"^Season(Permanent)?(Spring|Summer|Fall|Winter)$")), # Keyed: {1} in SeasonFullDate (Dates.xml)
    EntityPattern("Keyed", re.compile(r"^Location$")),                                                  # Label of a cell target (TargetInfo.Label): Keyed {TARGETLABEL} in DoWorkAtThing, {1} in UsingVerb
    EntityPattern("Keyed", re.compile(r"^(AnimalsLower|RelicLower|RelicsLower|ItemsLower|People)$")),   # Keyed: {1} in ChooseThingsDesc, MessageNewColonyMax
    EntityPattern("Keyed", re.compile(r"^(Male|Female|All)$")),                                         # The plural form is declined: {GENDER} in PreceptDef ApparelDesired_*.description, {0} in GameConditionDef PsychicSuppression.description/letterText
    EntityPattern("Keyed", re.compile(r"^(FertilityLower|TemperatureLower|LightLower|FleshConsumption)$")),    # Keyed: StatsReport_MultiplierFor
]

PLURAL_ENTITY_PATTERNS = [
    EntityPattern("MemeDef", re.compile(r"\.member$")),             # RoleBelieverCountDesc, MessageWarningPlayerDesignatedMining/TreeChopped and {IDEO_memberNamePlural}
    EntityPattern("OrderedTakeGroupDef", main_label_pattern),       # Keyed: {1_plural} in MaxPickUpAllowed
    EntityPattern("RoyalTitleDef", re.compile(r"\.(label|labelFemale)$")),    # Keyed: {TITLE} in LetterLawViolationDetectedForbiddenThingUse
    EntityPattern("ScenarioDef", re.compile(r"\.(xenotypeCounts|mutantCounts)\.\d+\.description$")),    # Keyed: {KINDLABEL} in PawnCount
    EntityPattern("ThingDef", re.compile(r"^(?!Filth_)\w+\.label$")),               # Keyed: DeepDrillExhausted, CommandAutoLoad, {ANIMALDEF_labelPlural} in PenCapacityDesc, and many others
    EntityPattern("ThingDef", re.compile(r"\.comps\.\w+\.chargeNoun$")),            # Keyed: {CHARGENOUN_plural} in Stat_Thing_Reload* and StatsReport_ReloadRemainingChargesMultipler
    EntityPattern("WeaponTraitDef", re.compile(r"\.abilityProps\.chargeNoun$")),    # Keyed: {CHARGENOUN_plural} (same as ThingDef chargeNoun)
    EntityPattern("XenotypeDef", main_label_pattern),                               # Keyed: {KINDLABEL} in PawnCount
    EntityPattern("Keyed", re.compile(r"^(Male|Female)$")),                         # {GENDER} in PreceptDef ApparelDesired_*.description, {0} in GameConditionDef PsychicSuppression.description/letterText
]

# Entities that are first put into the plural (nested {lookup: {lookup: X; Plural; 1}; Case; N}, or Pluralize in the game code: {X_plural}, {X_labelPlural}, etc.)
# and whose plural form is then declined (lookup in Case, or Pluralize(label, count), which internally takes Case column 1 of the plural form to agree with a number).
PLURAL_CASE_ENTITY_PATTERNS = [
    EntityPattern("OrderedTakeGroupDef", main_label_pattern),       # Code: {1_plural} -> lookup Case in MaxPickUpAllowed
    # Code (labelPlural is empty -> Pluralize(label)): {0} in PawnsKilled, DefInjected IncidentDef HerdMigration.letterText, MechCarrierRelease/MechCarrierDesc/MechCarrierAutofillDesc,
    # rule [lodgersPawnKind_labelPlural], {ANIMALKIND_labelPlural} in TileMutatorDef AnimalHabitat.description; nested lookup: {ANIMALKIND_label} in Keyed AnimalHabitat;
    # Pluralize(label, count): {KINDLABEL} in PawnCount, "N <animals>" in raid/threat lists and manhunter site labels. Also matches lifeStages.*.label(Male|Female)
    EntityPattern("PawnKindDef", re.compile(r"\.(label|labelMale|labelFemale)$")),
    EntityPattern("MutantDef", main_label_pattern),                 # Nested lookup: {KINDLABEL} in PawnCount
    EntityPattern("ScenarioDef", re.compile(r"\.(xenotypeCounts|mutantCounts)\.\d+\.description$")),    # Nested lookup: {KINDLABEL} in PawnCount
    # Nested lookup: {0} in ItemQuantityTooltip, TileMutatorDef PlantGrove/WildPlants/WildTropicalPlants.description;
    # code: {ANIMALDEF_labelPlural} in PenCapacityDesc, {BUILDING_labelPlural} in CannotAssignBedCannotBindToMoreBuildings, {0} in DeepDrillExhausted, CommandAutoLoad, LoadTransporters;
    # Pluralize(label, count): plant count in growing zone inspect string, building counts in mech cluster quest description
    EntityPattern("ThingDef", re.compile(r"^(?!Filth_)\w+\.label$")),
    EntityPattern("ThingDef", re.compile(r"\.comps\.\w+\.chargeNoun$")),            # Code: {CHARGENOUN_plural} in Stat_Thing_Reload* and StatsReport_ReloadRemainingChargesMultipler
    EntityPattern("WeaponTraitDef", re.compile(r"\.abilityProps\.chargeNoun$")),    # Code: {CHARGENOUN_plural} (same as ThingDef chargeNoun)
    EntityPattern("XenotypeDef", main_label_pattern),                               # Nested lookup: {KINDLABEL} in PawnCount
    EntityPattern("Keyed", re.compile(r"^Colonist$")),                              # Pluralize(Colonist, count) for a mutant count without description -> {KINDLABEL} in PawnCount
    EntityPattern("Keyed", re.compile(r"^(Male|Female|All)$")),                     # Nested lookup: {GENDER} in PreceptDef ApparelDesired_*.description (All for Gender.None), {0} in GameConditionDef PsychicSuppression.description/letterText
    EntityPattern("Keyed", re.compile(r"^Deity$")),                                 # Pluralize(Deity, count): {DEITYNOUN} in DeitiesRequired
]


@dataclass
class EntitiesGroup:
    name: str
    entities: set[str]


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


@dataclass
class WordInfoCollection:
    dlc_name: str
    actual_groups: list[EntitiesGroup]
    required_groups: list[EntitiesGroup]


@dataclass
class DlcWordInfo:
    name: str
    plural: WordInfoCollection
    case: WordInfoCollection


def load_dlc_wordinfo(dlc_name: str) -> DlcWordInfo:
    case_path = dlc_case_path(dlc_name)
    plural_path = dlc_plural_path(dlc_name)
    definjected_path = dlc_definjected_path(dlc_name)
    keyed_path = dlc_keyed_path(dlc_name)

    plural_actual_groups = get_wordinfo_entities(plural_path, index = 0)
    plural_required_groups = get_xml_entities(PLURAL_ENTITY_PATTERNS, definjected_path, keyed_path)

    case_actual_groups = get_wordinfo_entities(case_path, index = 0)
    case_required_xml_groups = get_xml_entities(CASE_ENTITY_PATTERNS, definjected_path, keyed_path)
    case_required_plural_groups = get_wordinfo_entities(plural_path, index = 1)
    case_required_groups = merge(case_required_xml_groups, case_required_plural_groups)

    return DlcWordInfo(
        name=dlc_name,
        plural=WordInfoCollection(dlc_name, plural_actual_groups, plural_required_groups),
        case=WordInfoCollection(dlc_name, case_actual_groups, case_required_groups),
    )


def detect_all_issues(wordinfo_collection_name: str, collection: WordInfoCollection, other_dlc_collections: list[WordInfoCollection]) -> list[Issue]:
    issues = list()
    actual_groups = collection.actual_groups
    required_groups = collection.required_groups

    for actual_group in actual_groups:
        for actual_entity in actual_group.entities:
            other_group_matches = list()
            own_group_matches = list()
            for required_group in required_groups:
                for required_entity in required_group.entities:
                    if is_match(actual_entity, required_entity):
                        if required_group.name == actual_group.name:
                            own_group_matches.append(f"'{required_entity}' ({required_group.name})")
                        else:
                            other_group_matches.append(f"'{required_entity}' ({required_group.name})")

            if len(own_group_matches) == 0:
                if len(other_group_matches) > 0:
                    issues.append(Issue(Severity.WARNING, group=actual_group.name, entity=actual_entity, message=f"Actual {wordinfo_collection_name} entity `{actual_entity}` ({actual_group.name}) matches required entity(es) in another group(s): {', '.join(other_group_matches)}"))
                    continue

                other_dlc_matches = find_required_matches_in_other_dlcs(actual_entity, other_dlc_collections)
                if len(other_dlc_matches) > 0:
                    issues.append(Issue(Severity.WARNING, group=actual_group.name, entity=actual_entity, message=f"Actual {wordinfo_collection_name} entity `{actual_entity}` ({actual_group.name}) is in wrong DLC, it matches required entity(es) in other DLC(s): {', '.join(other_dlc_matches)}"))
                else:
                    issues.append(Issue(Severity.ERROR, group=actual_group.name, entity=actual_entity, message=f"Actual {wordinfo_collection_name} entity `{actual_entity}` does not match any required entity"))

    for required_group in required_groups:
        for required_entity in required_group.entities:
            found_matches = list()
            for actual_group in actual_groups:
                matching_actual_entity = find_actual_match(required_entity=required_entity, actual_entities=actual_group.entities)
                if(matching_actual_entity != None):
                    found_matches.append(f"'{matching_actual_entity}' ({actual_group.name})")

            if len(found_matches) == 0:
                other_dlc_matches = find_actual_matches_in_other_dlcs(required_entity, other_dlc_collections)
                if len(other_dlc_matches) == 0:
                    issues.append(Issue(Severity.ERROR, group=required_group.name, entity=required_entity, message=f"Required entity `{required_entity}` ({required_group.name}) has no actual matches in {wordinfo_collection_name}"))
                elif all(is_required_in_own_dlc for _, is_required_in_own_dlc in other_dlc_matches):
                    # Otherwise the "wrong DLC" warning is already reported for the actual entity in the other DLC
                    issues.append(Issue(Severity.WARNING, group=required_group.name, entity=required_entity, message=f"Required entity `{required_entity}` ({required_group.name}) has actual matches in {wordinfo_collection_name} of other DLC(s) only: {', '.join(match for match, _ in other_dlc_matches)}"))
            elif len(found_matches) > 1:
                issues.append(Issue(Severity.INFO, group=required_group.name, entity=required_entity, message=f"Required entity `{required_entity}` ({required_group.name}) has {len(found_matches)} actual matches in {wordinfo_collection_name}: {', '.join(found_matches)}"))

    return issues


def find_required_matches_in_other_dlcs(actual_entity: str, other_dlc_collections: list[WordInfoCollection]) -> list[str]:
    matches = list()
    for other in other_dlc_collections:
        for required_group in other.required_groups:
            for required_entity in required_group.entities:
                if is_match(actual_entity, required_entity):
                    matches.append(f"'{required_entity}' ({required_group.name}, {other.dlc_name})")

    return matches


def find_actual_matches_in_other_dlcs(required_entity: str, other_dlc_collections: list[WordInfoCollection]) -> list[tuple[str, bool]]:
    """Returns matches with flags whether the matching actual entity is also required in its own DLC"""
    matches = list()
    for other in other_dlc_collections:
        for actual_group in other.actual_groups:
            matching_actual_entity = find_actual_match(required_entity=required_entity, actual_entities=actual_group.entities)
            if matching_actual_entity != None:
                is_required_in_own_dlc = any(is_match(matching_actual_entity, entity) for group in other.required_groups for entity in group.entities)
                matches.append((f"'{matching_actual_entity}' ({actual_group.name}, {other.dlc_name})", is_required_in_own_dlc))

    return matches


def get_wordinfo_entities(wordinfo_file_path: str, index: int) -> list[EntitiesGroup]:
    result = []
    current_group_name = UNDEFINED_GROUP_NAME
    current_group_entities = set()

    if not os.path.isfile(wordinfo_file_path):
        return result

    with open(wordinfo_file_path, encoding='utf-8-sig') as f:
        for line in f.readlines():
            line = line.strip()

            if(line.startswith(GROUP_HEADER_PREFIX)):
                result.append(EntitiesGroup(current_group_name, current_group_entities))
                current_group_entities = set()
                current_group_name = line.removeprefix(GROUP_HEADER_PREFIX)
            elif not line:
                continue
            else:
                current_group_entities.add(line.split(';')[index].strip().lower())

    result.append(EntitiesGroup(current_group_name, current_group_entities))

    return result


def merge(groups_left: list[EntitiesGroup], groups_right: list[EntitiesGroup]) -> list[EntitiesGroup]:
    merged = dict[str, EntitiesGroup]()

    for group in groups_left + groups_right:
        merged_group = merged.setdefault(group.name, EntitiesGroup(name=group.name, entities=set()))
        merged_group.entities |= group.entities

    return list(merged.values())


def get_xml_entities(entityPatterns: list[EntityPattern], definjected_folder: str, keyed_folder: str) -> list[EntitiesGroup]:
    entity_groups = dict[str, EntitiesGroup]()

    for entityPattern in entityPatterns:
        folder = keyed_folder if entityPattern.group == "Keyed" else os.path.join(definjected_folder, entityPattern.group)

        group = entity_groups.setdefault(entityPattern.group, EntitiesGroup(name=entityPattern.group, entities=set()))

        for xml_file in get_xml_file_paths(folder):
            collect_entities_from_xml(entityPattern, xml_file, group.name, group.entities)

    return list(entity_groups.values())


def collect_entities_from_xml(entityPattern: EntityPattern, xml_file_path: str, group: str, entities: set[str]):
    tree = ET.parse(xml_file_path)
    for elem in tree.iter():
        if elem.text is not None and is_entity_tag(entityPattern, group, elem.tag):
            entities.add(elem.text.lower().strip())  # Like LanguageWorker_Russian.TryLookUp


def is_entity_tag(entityPattern: EntityPattern, group: str, def_injected_tag: str) -> bool:
    return entityPattern.group == group and entityPattern.tag_pattern.search(def_injected_tag)


def find_actual_match(actual_entities: set[str], required_entity: str) -> str:
    for candidate in get_lookup_candidates(required_entity):
        if candidate in actual_entities:
            return candidate

    return None


def is_match(actual_entity: str, required_entity: str) -> bool:
    return actual_entity in get_lookup_candidates(required_entity)


def get_lookup_candidates(required_entity: str) -> Iterator[str]:
    # Logic from LanguageWorker_Russian.TryLookup
    num = len(required_entity)
    while num > 0:
        yield required_entity[:num]
        num = required_entity.rfind(' ', 0, num)


def dlc_case_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, 'WordInfo', 'Case.txt')


def dlc_plural_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, 'WordInfo', 'Plural.txt')


def dlc_definjected_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, 'DefInjected')


def dlc_keyed_path(dlc_name: str) -> str:
    return os.path.join(dlc_name, 'Keyed')


# ---------------------------------------------------------------------------
# Полные записи словаря
# ---------------------------------------------------------------------------

class WordInfoError(Exception):
    """Ошибка с понятным переводчику текстом."""


@dataclass
class WordInfoRecord:
    group: str
    key: str            # forms[0] в нижнем регистре, как в LanguageWordInfo
    forms: list[str]
    line_no: int        # с 1


def read_wordinfo_records(wordinfo_file_path: str) -> list[WordInfoRecord]:
    """Все записи словаря с группой, формами и номером строки. Нет файла — пустой список."""
    result = []
    current_group_name = UNDEFINED_GROUP_NAME

    if not os.path.isfile(wordinfo_file_path):
        return result

    with open(wordinfo_file_path, encoding='utf-8-sig') as f:
        for line_no, line in enumerate(f.readlines(), start=1):
            line = line.strip()

            if line.startswith(GROUP_HEADER_PREFIX):
                current_group_name = line.removeprefix(GROUP_HEADER_PREFIX)
            elif line:
                forms = [form.strip() for form in line.split(';')]
                result.append(WordInfoRecord(current_group_name, forms[0].lower(), forms, line_no))

    return result


# ---------------------------------------------------------------------------
# Поиск сущности по файлу и строке
# ---------------------------------------------------------------------------

@dataclass
class LocatedEntity:
    dlc: str
    group: str          # тип дефа или "Keyed"
    tag: str
    value: str | None   # None — списковое поле (<li>), сущностью быть не может
    file: str           # путь относительно корня репозитория
    line: int


def locate_entity(path: str, line: int) -> LocatedEntity:
    rel_path = _repo_relative_path(path)
    dlc, group = _dlc_and_group_from_path(rel_path)
    tag, value = _element_at_line(REPO_ROOT / rel_path, line)
    return LocatedEntity(dlc, group, tag, value, rel_path, line)


def _repo_relative_path(path: str) -> str:
    abs_path = os.path.abspath(path if os.path.isabs(path) else REPO_ROOT / path)
    root = str(REPO_ROOT)
    if os.path.normcase(os.path.commonpath([abs_path, root])) != os.path.normcase(root):
        raise WordInfoError(f"Файл не из репозитория локализации: {path}")
    if not os.path.isfile(abs_path):
        raise WordInfoError(f"Файл не найден: {path}")
    return os.path.relpath(abs_path, root)


def _dlc_and_group_from_path(rel_path: str) -> tuple[str, str]:
    parts = Path(rel_path).parts
    dlc_by_name = {name.lower(): name for name in DLC_DIR_NAMES}
    dlc = dlc_by_name.get(parts[0].lower()) if parts else None
    if dlc is not None and parts[-1].lower().endswith('.xml'):
        if len(parts) >= 4 and parts[1].lower() == 'definjected':
            return dlc, parts[2]
        if len(parts) >= 3 and parts[1].lower() == 'keyed':
            return dlc, "Keyed"
    raise WordInfoError(f"Файл не из <DLC>/DefInjected/<Тип>/ или <DLC>/Keyed/: {rel_path}")


def _element_at_line(abs_path: Path, line: int) -> tuple[str, str | None]:
    """Тег и текст прямого потомка корня, внутрь которого попадает строка line."""
    parser = xml.parsers.expat.ParserCreate()
    depth = 0
    current = None      # [tag, start_line, text_parts, has_children]
    found = None

    def start(tag, _attrs):
        nonlocal depth, current
        depth += 1
        if depth == 2:
            current = [tag, parser.CurrentLineNumber, [], False]
        elif depth > 2 and current is not None:
            current[3] = True

    def end(_tag):
        nonlocal depth, current, found
        if depth == 2 and current is not None:
            tag, start_line, text_parts, has_children = current
            if found is None and start_line <= line <= parser.CurrentLineNumber:
                found = (tag, None if has_children and not ''.join(text_parts).strip() else ''.join(text_parts))
            current = None
        depth -= 1

    def chars(data):
        # Текст до первого дочернего элемента — как elem.text в ElementTree
        if depth == 2 and current is not None and not current[3]:
            current[2].append(data)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars

    try:
        with open(abs_path, 'rb') as f:
            parser.ParseFile(f)
    except xml.parsers.expat.ExpatError as e:
        raise WordInfoError(f"Не удалось разобрать XML {abs_path}: {e}")

    if found is None:
        raise WordInfoError(f"На строке {line} нет тега. Поставьте курсор на строку с тегом.")
    return found


# ---------------------------------------------------------------------------
# Требования к одной сущности
# ---------------------------------------------------------------------------

class Status(Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    OK = "OK"                   # есть совпадение в своей DLC
    OTHER_DLC = "OTHER_DLC"     # совпадения только в других DLC (WARNING CI)
    MISSING = "MISSING"         # совпадений нет (ERROR CI)
    PENDING = "PENDING"         # форма мн. ч. неизвестна, пока нет записи Plural
    NOT_ENTITY = "NOT_ENTITY"   # списковое поле


COLLECTION_CASE = "Case"
COLLECTION_PLURAL = "Plural"
COLLECTION_CASE_PLURAL = "Case (мн. ч.)"


@dataclass
class Match:
    dlc: str
    group: str
    key: str
    exact: bool     # False — совпадение только по префиксу


@dataclass
class Requirement:
    collection: str
    entity: str | None
    required: bool
    status: Status
    matches: list[Match] = field(default_factory=list)


@dataclass
class WordInfoContext:
    dlcs: dict[str, DlcWordInfo]
    plural_records: dict[str, list[WordInfoRecord]]


def load_context() -> WordInfoContext:
    """Данные всех DLC. Пути относительные — запускать из корня репозитория."""
    return WordInfoContext(
        dlcs={name: load_dlc_wordinfo(name) for name in DLC_DIR_NAMES},
        plural_records={name: read_wordinfo_records(dlc_plural_path(name)) for name in DLC_DIR_NAMES},
    )


def requirements_for(dlc: str, group: str, tag: str, value: str | None, ctx: WordInfoContext | None = None) -> list[Requirement]:
    if value is None:
        return [Requirement(collection="—", entity=None, required=False, status=Status.NOT_ENTITY)]

    if ctx is None:
        ctx = load_context()

    entity = value.lower().strip()  # Like collect_entities_from_xml

    case_required = any(is_entity_tag(p, group, tag) for p in CASE_ENTITY_PATTERNS)
    plural_required = any(is_entity_tag(p, group, tag) for p in PLURAL_ENTITY_PATTERNS)

    case_req = _requirement(COLLECTION_CASE, entity, case_required, dlc, [(d.name, d.case) for d in ctx.dlcs.values()])
    plural_req = _requirement(COLLECTION_PLURAL, entity, plural_required, dlc, [(d.name, d.plural) for d in ctx.dlcs.values()])
    result = [case_req, plural_req]

    if plural_required:
        if not plural_req.matches:
            result.append(Requirement(COLLECTION_CASE_PLURAL, entity=None, required=True, status=Status.PENDING))
        else:
            first = plural_req.matches[0]
            record = next(r for r in ctx.plural_records[first.dlc] if r.group == first.group and r.key == first.key)
            plural_form = record.forms[1].lower()   # Like get_wordinfo_entities(plural, index=1)
            result.append(_requirement(COLLECTION_CASE_PLURAL, plural_form, True, dlc, [(d.name, d.case) for d in ctx.dlcs.values()]))

    return result


def _requirement(collection: str, entity: str, required: bool, own_dlc: str, collections: list[tuple[str, WordInfoCollection]]) -> Requirement:
    matches = []
    for dlc_name, wordinfo in collections:
        for actual_group in wordinfo.actual_groups:
            key = find_actual_match(actual_entities=actual_group.entities, required_entity=entity)
            if key is not None:
                matches.append(Match(dlc_name, actual_group.name, key, exact=(key == entity)))

    if not required:
        status = Status.NOT_REQUIRED
    elif any(m.dlc == own_dlc for m in matches):
        status = Status.OK
    elif matches:
        status = Status.OTHER_DLC
    else:
        status = Status.MISSING

    return Requirement(collection, entity, required, status, matches)
