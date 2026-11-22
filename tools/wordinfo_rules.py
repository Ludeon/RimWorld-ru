"""Which translated strings are WordInfo entities and which dictionary forms they need.

Each rule describes one kind of tag (a DefInjected field or a Keyed key) and the forms
the game or the translation requests for its value:

    Form.CASE         - the value itself is declined: a line in Case.txt
    Form.PLURAL       - the value is put into the plural: a line in Plural.txt
    Form.PLURAL_CASE  - the plural form is then declined: a line in Case.txt for the plural form
                        (a nested {lookup: {lookup: X; Plural; 1}; Case; N}, or {X_plural}/{X_labelPlural} + lookup in Case)
    Form.COUNTED      - the game calls Pluralize(value, count) to agree it with a number. LanguageWorker_Russian
                        then looks up column 1 of Case for both the value and its plural form, so it needs all the forms above

Forms imply other forms (see IMPLIED_FORMS), e.g. PLURAL_CASE needs PLURAL to know the plural form.

A tag can match several rules; its forms are the union of their forms.
`usage` tells a translator where the form is actually requested.
"""
from __future__ import annotations

import re
from enum import Flag
from re import Pattern


class Form(Flag):
    NONE = 0
    CASE = 1
    PLURAL = 2
    PLURAL_CASE = 4
    COUNTED = 8


# Form -> forms it requires as well
IMPLIED_FORMS: dict[Form, Form] = {
    Form.PLURAL_CASE: Form.PLURAL,
    Form.COUNTED: Form.CASE | Form.PLURAL | Form.PLURAL_CASE,
}

# Forms that disappear when the def has an explicit plural label (the game then uses it instead of Pluralize)
PLURAL_FORMS = Form.PLURAL | Form.PLURAL_CASE | Form.COUNTED


KEYED_GROUP = "Keyed"


class EntityRule:
    def __init__(self, group: str, tag_regex: str, forms: Form, usage: str = "", explicit_plural_suffix: str | None = None):
        self.group: str = group                     # DefInjected def type (folder name) or KEYED_GROUP
        self.tag_pattern: Pattern[str] = re.compile(tag_regex)
        self.forms: Form = expand_forms(forms)
        self.usage: str = usage
        # If the translation has a tag "<this tag><suffix>" (e.g. "Muffalo.label" + "Plural"),
        # the game takes the plural from it, so the plural forms of this tag are not required
        self.explicit_plural_suffix: str | None = explicit_plural_suffix

    def matches(self, group: str, tag: str) -> bool:
        return self.group == group and self.tag_pattern.search(tag) is not None

    def get_forms(self, tag: str, group_tags: set[str]) -> Form:
        """Forms of a matching tag; group_tags are all tags of the same group in the same DLC."""
        if self.explicit_plural_suffix is not None and (tag + self.explicit_plural_suffix) in group_tags:
            return self.forms & ~PLURAL_FORMS
        return self.forms


def expand_forms(forms: Form) -> Form:
    """Adds implied forms until nothing changes."""
    result = forms
    changed = True
    while changed:
        changed = False
        for form, implied in IMPLIED_FORMS.items():
            if (result & form) == form and (result & implied) != implied:
                result = result | implied
                changed = True
    return result


MAIN_LABEL = r"^\w+\.label$"
CASE = Form.CASE
PLURAL = Form.PLURAL
PLURAL_CASE = Form.PLURAL_CASE
COUNTED = Form.COUNTED


ENTITY_RULES: list[EntityRule] = [
    EntityRule("AbilityDef", r"\.(label|verbProperties\.label)$", CASE,
               "Keyed: CannotUseAbility, UsingVerb, UsingVerbNoTarget, AbilityReadyText, AbilityNeurotrainerUsed, PsycastNeurotrainerUseLabel, "
               "PsycastNeurotrainerAbilityAlreadyLearned, {ABILITY} in PsylinkTooLowForGainAbility and AbilityIdeoConvertBreakdownUsingAbility"),
    EntityRule("BodyDef", r"\.customLabel$", CASE,
               "Body part: {1} in HediffDef.labelNounPretty, Keyed MissingPartWithLabel, {2} in IncidentDef Disease_OrganDecay.letterText"),
    EntityRule("BodyPartDef", r"\.label$", CASE,
               "Same as BodyDef.customLabel"),
    EntityRule("ChemicalDef", MAIN_LABEL, CASE,
               "Keyed: LetterDrugBinge, LetterLabelDrugBinge, LetterNewlyAddicted, LetterLabelNewlyAddicted, DrugEffectMultiplier, AddictionChanceFactor "
               "and neighbouring Gene*/Overdose*/Tolerance* keys, GeneDefChemicalNeedDurationDesc, {CHEMICAL_label} in ChemicalDependency"),
    EntityRule("DamageDef", MAIN_LABEL, CASE,
               "Keyed: {DAMAGE_label} in DamageFactor, DamageFactorWeakness, DamageFactorResistance"),
    EntityRule("FactionDef", r"\.pawnsPlural$", CASE,
               "{2} in FactionDef.messageDefendersAttacking, Keyed AlertHostilesWakingUpDesc, AlertNoBabyFeederDesc, CaravanDemand, LetterBossgroupArrived, "
               "MessageAnimalIsVeneratedForAllColonists, NoColonistWithSkillTip etc., rules [asker_faction_pawnsPlural]/[enemyFaction_pawnsPlural] in QuestScriptDef"),
    EntityRule("FactionDef", r"\.pawnSingular$", CASE,
               "Keyed: CommandBedSetOwnerDesc, RemainX, LetterChildLegalStatus"),
    EntityRule("FactionDef", r"\.royalFavorLabel$", CASE,
               "Keyed: {FACTION_royalFavorLabel}/{FAVOR} (AcceptRoyalFavorDesc, NotEnoughFavor, ReturnAllPermits_*...), Reward_RoyalFavor, RoyalFavorTip, rules [*_royalFavorLabel]"),
    EntityRule("FactionDef", r"\.(leaderTitle|leaderTitleFemale)$", CASE,
               "Rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)"),
    EntityRule("GameConditionDef", MAIN_LABEL, CASE,
               "Keyed: StatsReport_MultiplierFor (noxious haze, drought, toxic fallout)"),
    EntityRule("GeneDef", MAIN_LABEL, CASE,
               "Keyed: MessageGeneMissingPrerequisite"),
    EntityRule("HediffDef", r"^\w+\.(label|overrideLabel)$", CASE,
               "Keyed: AlreadyHasHediff, RemovePart, HealingHealHediff, LetterDisease_Blocked, {HEDIFF} in MessageSuccessfullyRemovedHediff, "
               "{IMPLANT} in RoyalImplantIllegalUseWarning, StatsReport_MultiplierFor (shambler corpse)"),
    EntityRule("HediffDef", r"\.comps\.\w+\.permanentLabel$", CASE,
               "Same as HediffDef.label"),
    EntityRule("HediffDef", r"\.labelNoun$", CASE,
               "Rule [CULPRITHEDIFF_labelNoun] in RulePackDef Transition_Died/Transition_Downed (RulePacks_Transitions.xml)"),
    EntityRule("HediffDef", r"\.tools\.\w+\.label$", CASE,
               "Attack \"tool\" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs"),
    EntityRule("IssueDef", MAIN_LABEL, CASE,
               "Keyed: {PRECEPT} in MessageRitualMissingTarget, MessageBuildingMissingRitual"),
    EntityRule("MapGeneratorDef", MAIN_LABEL, CASE,
               "Keyed: CannotUseReason_PocketMap, CommandViewPocketMapLabel, CommandViewPocketMapDesc, ExitPortal"),
    EntityRule("MemeDef", r"\.(label|worshipRoomLabel)$", CASE,
               "label: Keyed {MEME} in CannotRemoveMemeRequired(Player); worshipRoomLabel: rule [altarRoomLabel] (RulePacks_Ideo_Description.xml), Keyed CleanRoom"),
    EntityRule("MemeDef", r"\.member$", CASE | PLURAL,
               "Follower name. Case: no lookup currently, but possible to add it. "
               "Plural: RoleBelieverCountDesc, MessageWarningPlayerDesignatedMining/TreeChopped and {IDEO_memberNamePlural}"),
    EntityRule("MutantDef", r"\.(label|labelNoLocation)$", CASE,
               "label: Keyed {KINDLABEL} in PawnCount, {0} in SourceToolLabel; tools.*.labelNoLocation: no lookup found, check if can be used for combat logs"),
    EntityRule("MutantDef", MAIN_LABEL, PLURAL_CASE,
               "Plural case (nested lookup): {KINDLABEL} in PawnCount"),
    EntityRule("OrderedTakeGroupDef", MAIN_LABEL, CASE | PLURAL | PLURAL_CASE,
               "Keyed: {1_plural} in MaxPickUpAllowed (the plural form is declined)"),
    EntityRule("PawnCapacityDef", r"\.(label|labelDrones|labelMechanoids|labelAnomalyEntity)$", CASE,
               "label: Keyed RequiredCapacity; labelDrones/labelMechanoids/labelAnomalyEntity: can use for combat logs"),
    EntityRule("PawnKindDef", r"\.(label|labelMale|labelFemale)$", CASE | COUNTED,
               "Case: Keyed PawnsKilled, PawnCount, MechCarrierRelease, MechCarrierDesc, AlertWarqueenHasLowResources, Summon/CannotSummon and many others; "
               "DefInjected IncidentDef HerdMigration.letterText; rules [lodgersPawnKind_label(Plural)]; plus any {X_labelShort} of unnamed animals. "
               "Plural case (when labelPlural is absent the game calls Pluralize(label)): {0} in PawnsKilled, HerdMigration.letterText, MechCarrierRelease/Desc/AutofillDesc, "
               "rule [lodgersPawnKind_labelPlural]. Counted, Pluralize(label, count): {KINDLABEL} in PawnCount, \"N <animals>\" in raid/threat lists and manhunter site labels. "
               "Also matches lifeStages.*.label(Male|Female). "
               "NOTE: {ANIMALKIND_labelPlural} in TileMutatorDef AnimalHabitat.description and nested lookup {ANIMALKIND_label} in Keyed AnimalHabitat (Odyssey) "
               "pluralize label even when labelPlural exists. Not checked here: an animal kind usually has the label of its race ThingDef, "
               "whose plural is required anyway",
               explicit_plural_suffix="Plural"),
    EntityRule("PawnKindDef", r"\.(labelPlural|labelMalePlural|labelFemalePlural)$", CASE,
               "Explicit plural labels: same places as the plural case of PawnKindDef.label"),
    EntityRule("PlanetLayerDef", MAIN_LABEL, CASE,
               "Keyed: {LAYER}/{LAYER_label} in QuestRequiredLayer, CannotPerformPlanetLayer, ThisWillNotAffectLayer, CannotAcceptQuestFromLayer, "
               "CantStartRitualLayer, WorldSelectLayer, TransportPodDestinationNoPath; CannotFunctionOnLayer"),
    EntityRule("PreceptDef", r"IdeoRole_.*?\.label$", CASE,
               "Ideology leader title: rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)"),
    EntityRule("RoomRoleDef", MAIN_LABEL, CASE,
               "Keyed: CleanRoom, NotInRoomRole; rule [altarRoomLabel] (worship room)"),
    EntityRule("RoyalTitleDef", r"\.(label|labelFemale)$", CASE | PLURAL,
               "Case: Keyed {TITLE} in LetterGainedRoyalTitle, Reward_Title, PsycastIsIllegal, RequestChangeRoyalHeir, QuestThroneRoomRequirementsUnsatisfied... "
               "Plural: {TITLE} in LetterLawViolationDetectedForbiddenThingUse"),
    EntityRule("ScenarioDef", r"\.(xenotypeCounts|mutantCounts)\.\d+\.description$", CASE | PLURAL | PLURAL_CASE,
               "The scenario's xenotypeCounts/mutantCounts description is substituted into {KINDLABEL} of the PawnCount key (nested lookup)"),
    EntityRule("SitePartDef", MAIN_LABEL, CASE,
               "Keyed: ApproachSite, ApproachingSite, {CAMP_label} in MessageCampDetected; DefInjected SitePartDef.approachOrderString/approachingReportString"),
    EntityRule("SkillDef", MAIN_LABEL, CASE,
               "Keyed: PassionModAdd, PassionModDrop, {SKILL} in DeathrestLostSkill; DefInjected GeneTemplateDef Aptitude*.description"),
    EntityRule("StyleCategoryDef", MAIN_LABEL, CASE,
               "Keyed: OverriddenByStyle"),
    EntityRule("TerrainDef", MAIN_LABEL, CASE,
               "Keyed: MessageCannotBePlacedOn"),
    EntityRule("ThingDef", r"^(?!Filth_)\w+\.label$", CASE | COUNTED,
               "The most common entity. Case: Keyed RecipeMake, RemoveSliderText, CorpseLabel, MeatLabel, {0} in SourceToolLabel, {AMMO_label} in Reload*, and many others. "
               "Plural case: nested lookup {0} in ItemQuantityTooltip, TileMutatorDef PlantGrove/WildPlants/WildTropicalPlants.description; "
               "code: {ANIMALDEF_labelPlural} in PenCapacityDesc, {BUILDING_labelPlural} in CannotAssignBedCannotBindToMoreBuildings, {0} in DeepDrillExhausted, CommandAutoLoad, LoadTransporters; "
               "Pluralize(label, count): plant count in growing zone inspect string, building counts in mech cluster quest description"),
    EntityRule("ThingDef", r"^Filth_\w+\.label$", CASE,
               "Filth: same places as other ThingDef labels, but never put into the plural"),
    EntityRule("ThingDef", r"\.meatLabel$", CASE,
               "Label of generated meat: declined in the same places as ThingDef.label (recipes, {TargetA}, FloatMenu etc.)"),
    EntityRule("ThingDef", r"\.comps\.\w+\.chargeNoun$", CASE | PLURAL | PLURAL_CASE,
               "Keyed: {CHARGENOUN} in Stat_Thing_ReloadPerCharge_Name/_Desc; {CHARGENOUN_plural} in Stat_Thing_Reload* and StatsReport_ReloadRemainingChargesMultipler"),
    EntityRule("ThingDef", r"\.comps\.CompBiosculpterPod_\w+\.label$", CASE,
               "Biosculpter cycle: {CYCLE} in Biosculpter*Message, BiosculpterPodCycleStandby, OnCompletionOfCycle, BiosculpterNoCoditionsToHeal; "
               "{0} in BiosculpterPodCycleCommand, BiosculpterCannotStartCycle, EnterBiosculpterPod"),
    EntityRule("ThingDef", r"\.tools\.\w+\.label$", CASE,
               "Attack \"tool\" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs, can add lookup there"),
    EntityRule("ToolCapacityDef", MAIN_LABEL, CASE,
               "No lookup currently. Can add it for combat logs"),
    EntityRule("WeaponTraitDef", r"\.abilityProps\.chargeNoun$", CASE | PLURAL | PLURAL_CASE,
               "Same as ThingDef chargeNoun"),
    EntityRule("WorldObjectDef", MAIN_LABEL, CASE,
               "Keyed: VisitEscapeShip, VisitPeaceTalks, CaravanVisiting, LetterCaravanEnteredMap ({1_definite}), LetterLabelCaravanEnteredMap, GiveToCaravan"),
    EntityRule("XenotypeDef", MAIN_LABEL, CASE | PLURAL | PLURAL_CASE,
               "Keyed: {KINDLABEL} in PawnCount (nested lookup for the plural)"),

    EntityRule(KEYED_GROUP, r"^Animal$", CASE,
               "Keyed: CommandBedSetOwnerDesc (bed for an animal)"),
    EntityRule(KEYED_GROUP, r"^CaravanLeaderCaravanName$", CASE,
               "Keyed: GiveToCaravan (caravan name \"Name's caravan\")"),
    EntityRule(KEYED_GROUP, r"^NamedXenogerm$", CASE,
               "Keyed: InspectGenesDesc ({0_labelShort} of a xenogerm)"),
    EntityRule(KEYED_GROUP, r"^(GenepackPlural|XenotypeName)$", CASE,
               "Keyed: CannotSaveXenogermTemplate"),
    EntityRule(KEYED_GROUP, r"^Slave$", CASE,
               "Keyed: RemainX, LetterChildLegalStatus ({0_legalStatus})"),
    EntityRule(KEYED_GROUP, r"^Colonist$", CASE | COUNTED,
               "Keyed: RemainX, LetterChildLegalStatus ({0_legalStatus}). "
               "Counted: Pluralize(Colonist, count) for a mutant count without description -> {KINDLABEL} in PawnCount"),
    EntityRule(KEYED_GROUP, r"^AreaLower$", CASE,
               "Keyed: {1} in CannotGenericWork, PrioritizeGeneric, UsingVerb; DefInjected JobDef.reportString ({TargetA} when the target is a cell)"),
    EntityRule(KEYED_GROUP, r"^Quadrum(Aprimay|Jugust|Septober|Decembary)$", CASE,
               "Keyed: {1} in DateReadout, FullDate, SeasonFullDate (Dates.xml)"),
    EntityRule(KEYED_GROUP, r"^Season(Permanent)?(Spring|Summer|Fall|Winter)$", CASE,
               "Keyed: {1} in SeasonFullDate (Dates.xml)"),
    EntityRule(KEYED_GROUP, r"^Location$", CASE,
               "Label of a cell target (TargetInfo.Label): Keyed {TARGETLABEL} in DoWorkAtThing, {1} in UsingVerb"),
    EntityRule(KEYED_GROUP, r"^(AnimalsLower|RelicLower|RelicsLower|ItemsLower|People)$", CASE,
               "Keyed: {1} in ChooseThingsDesc, MessageNewColonyMax"),
    EntityRule(KEYED_GROUP, r"^(Male|Female)$", CASE | PLURAL | PLURAL_CASE,
               "The plural form is declined (nested lookup): {GENDER} in PreceptDef ApparelDesired_*.description, {0} in GameConditionDef PsychicSuppression.description/letterText"),
    EntityRule(KEYED_GROUP, r"^All$", CASE | PLURAL_CASE,
               "The plural form is declined (nested lookup): {GENDER} in PreceptDef ApparelDesired_*.description (for Gender.None)"),
    EntityRule(KEYED_GROUP, r"^(FertilityLower|TemperatureLower|LightLower|FleshConsumption)$", CASE,
               "Keyed: StatsReport_MultiplierFor"),
    EntityRule(KEYED_GROUP, r"^Deity$", COUNTED,
               "Counted, Pluralize(Deity, count): {DEITYNOUN} in DeitiesRequired"),
]
