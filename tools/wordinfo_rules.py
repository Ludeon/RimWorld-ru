"""Which translated strings are WordInfo entities and which dictionary forms they need.

Each rule describes one kind of tag (a DefInjected field or a Keyed key) and the forms
the game or the translation requests for its value:

    Form.CASE         - the value itself is declined: a line in Case.txt
    Form.PLURAL       - the value is put into the plural: a line in Plural.txt
    Form.PLURAL_CASE  - the plural form is then declined: a line in Case.txt for the plural form
                        (a nested {lookup: {lookup: X; Plural; 1}; Case; N}, or {X_plural}/{X_labelPlural} + lookup in Case).
                        Includes PLURAL: the plural form comes from Plural.txt
    Form.COUNTED      - the game calls Pluralize(value, count) to agree it with a number. LanguageWorker_Russian
                        then looks up column 1 of Case for both the value and its plural form, so it is CASE + PLURAL_CASE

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
    PLURAL_CASE = 4 | PLURAL
    COUNTED = CASE | PLURAL_CASE


KEYED_GROUP = "Keyed"
MAIN_LABEL = r"^\w+\.label$"


class EntityRule:
    def __init__(self, group: str, tag_regex: str, forms: Form, usage: str = ""):
        self.group: str = group                     # DefInjected def type (folder name) or KEYED_GROUP
        self.tag_pattern: Pattern[str] = re.compile(tag_regex)
        self.forms: Form = forms
        self.usage: str = usage

    def matches(self, group: str, tag: str) -> bool:
        return self.group == group and self.tag_pattern.search(tag) is not None


ENTITY_RULES: list[EntityRule] = [
    EntityRule(
        group="AbilityDef",
        tag_regex=r"\.(label|verbProperties\.label)$",
        forms=Form.CASE,
        usage="Keyed: CannotUseAbility, UsingVerb, UsingVerbNoTarget, AbilityReadyText, AbilityNeurotrainerUsed, PsycastNeurotrainerUseLabel, "
              "PsycastNeurotrainerAbilityAlreadyLearned, {ABILITY} in PsylinkTooLowForGainAbility and AbilityIdeoConvertBreakdownUsingAbility"),
    EntityRule(
        group="BodyDef",
        tag_regex=r"\.customLabel$",
        forms=Form.CASE,
        usage="Body part: {1} in HediffDef.labelNounPretty, Keyed MissingPartWithLabel, {2} in IncidentDef Disease_OrganDecay.letterText"),
    EntityRule(
        group="BodyPartDef",
        tag_regex=r"\.label$",
        forms=Form.CASE,
        usage="Same as BodyDef.customLabel"),
    EntityRule(
        group="ChemicalDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: LetterDrugBinge, LetterLabelDrugBinge, LetterNewlyAddicted, LetterLabelNewlyAddicted, DrugEffectMultiplier, AddictionChanceFactor "
              "and neighbouring Gene*/Overdose*/Tolerance* keys, GeneDefChemicalNeedDurationDesc, {CHEMICAL_label} in ChemicalDependency"),
    EntityRule(
        group="DamageDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: {DAMAGE_label} in DamageFactor, DamageFactorWeakness, DamageFactorResistance"),
    EntityRule(
        group="FactionDef",
        tag_regex=r"\.pawnsPlural$",
        forms=Form.CASE,
        usage="{2} in FactionDef.messageDefendersAttacking, Keyed AlertHostilesWakingUpDesc, AlertNoBabyFeederDesc, CaravanDemand, LetterBossgroupArrived, "
              "MessageAnimalIsVeneratedForAllColonists, NoColonistWithSkillTip etc., rules [asker_faction_pawnsPlural]/[enemyFaction_pawnsPlural] in QuestScriptDef"),
    EntityRule(
        group="FactionDef",
        tag_regex=r"\.pawnSingular$",
        forms=Form.CASE,
        usage="Keyed: CommandBedSetOwnerDesc, RemainX, LetterChildLegalStatus"),
    EntityRule(
        group="FactionDef",
        tag_regex=r"\.royalFavorLabel$",
        forms=Form.CASE,
        usage="Keyed: {FACTION_royalFavorLabel}/{FAVOR} (AcceptRoyalFavorDesc, NotEnoughFavor, ReturnAllPermits_*...), Reward_RoyalFavor, RoyalFavorTip, rules [*_royalFavorLabel]"),
    EntityRule(
        group="FactionDef",
        tag_regex=r"\.(leaderTitle|leaderTitleFemale)$",
        forms=Form.CASE,
        usage="Rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)"),
    EntityRule(
        group="GameConditionDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: StatsReport_MultiplierFor (noxious haze, drought, toxic fallout)"),
    EntityRule(
        group="GeneDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: MessageGeneMissingPrerequisite"),
    EntityRule(
        group="HediffDef",
        tag_regex=r"^\w+\.(label|overrideLabel)$",
        forms=Form.CASE,
        usage="Keyed: AlreadyHasHediff, RemovePart, HealingHealHediff, LetterDisease_Blocked, {HEDIFF} in MessageSuccessfullyRemovedHediff, "
              "{IMPLANT} in RoyalImplantIllegalUseWarning, StatsReport_MultiplierFor (shambler corpse)"),
    EntityRule(
        group="HediffDef",
        tag_regex=r"\.comps\.\w+\.permanentLabel$",
        forms=Form.CASE,
        usage="Same as HediffDef.label"),
    EntityRule(
        group="HediffDef",
        tag_regex=r"\.labelNoun$",
        forms=Form.CASE,
        usage="Rule [CULPRITHEDIFF_labelNoun] in RulePackDef Transition_Died/Transition_Downed (RulePacks_Transitions.xml)"),
    EntityRule(
        group="HediffDef",
        tag_regex=r"\.tools\.\w+\.label$",
        forms=Form.CASE,
        usage="Attack \"tool\" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs"),
    EntityRule(
        group="IssueDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: {PRECEPT} in MessageRitualMissingTarget, MessageBuildingMissingRitual"),
    EntityRule(
        group="MapGeneratorDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: CannotUseReason_PocketMap, CommandViewPocketMapLabel, CommandViewPocketMapDesc, ExitPortal"),
    EntityRule(
        group="MemeDef",
        tag_regex=r"\.(label|worshipRoomLabel)$",
        forms=Form.CASE,
        usage="label: Keyed {MEME} in CannotRemoveMemeRequired(Player); worshipRoomLabel: rule [altarRoomLabel] (RulePacks_Ideo_Description.xml), Keyed CleanRoom"),
    EntityRule(
        group="MemeDef",
        tag_regex=r"\.member$",
        forms=Form.CASE | Form.PLURAL,
        usage="Follower name. Case: no lookup currently, but possible to add it. "
              "Plural: RoleBelieverCountDesc, MessageWarningPlayerDesignatedMining/TreeChopped and {IDEO_memberNamePlural}"),
    EntityRule(
        group="MutantDef",
        tag_regex=r"\.(label|labelNoLocation)$",
        forms=Form.CASE,
        usage="label: Keyed {KINDLABEL} in PawnCount, {0} in SourceToolLabel; tools.*.labelNoLocation: no lookup found, check if can be used for combat logs"),
    EntityRule(
        group="MutantDef",
        tag_regex=MAIN_LABEL,
        forms=Form.PLURAL_CASE,
        usage="Plural case (nested lookup): {KINDLABEL} in PawnCount"),
    EntityRule(
        group="OrderedTakeGroupDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="Keyed: {1_plural} in MaxPickUpAllowed (the plural form is declined)"),
    EntityRule(
        group="PawnCapacityDef",
        tag_regex=r"\.(label|labelDrones|labelMechanoids|labelAnomalyEntity)$",
        forms=Form.CASE,
        usage="label: Keyed RequiredCapacity; labelDrones/labelMechanoids/labelAnomalyEntity: can use for combat logs"),
    EntityRule(
        group="PawnKindDef",
        tag_regex=r"\.(label|labelMale|labelFemale)$",
        forms=Form.COUNTED,
        usage="Case: Keyed PawnsKilled, PawnCount, MechCarrierRelease, MechCarrierDesc, AlertWarqueenHasLowResources, Summon/CannotSummon and many others; "
              "DefInjected IncidentDef HerdMigration.letterText; rules [lodgersPawnKind_label(Plural)]; plus any {X_labelShort} of unnamed animals. "
              "Plural case (the game calls Pluralize(label) when labelPlural is absent): {0} in PawnsKilled, HerdMigration.letterText, MechCarrierRelease/Desc/AutofillDesc, "
              "rule [lodgersPawnKind_labelPlural]; {ANIMALKIND_labelPlural} in TileMutatorDef AnimalHabitat.description and nested lookup {ANIMALKIND_label} "
              "in Keyed AnimalHabitat (Odyssey) pluralize label even when labelPlural exists. "
              "Counted, Pluralize(label, count): {KINDLABEL} in PawnCount, \"N <animals>\" in raid/threat lists and manhunter site labels. "
              "Also matches lifeStages.*.label(Male|Female)"),
    EntityRule(
        group="PawnKindDef",
        tag_regex=r"\.(labelPlural|labelMalePlural|labelFemalePlural)$",
        forms=Form.CASE,
        usage="Explicit plural labels: used instead of Pluralize(label) in the game code (not in AnimalHabitat)"),
    EntityRule(
        group="PlanetLayerDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: {LAYER}/{LAYER_label} in QuestRequiredLayer, CannotPerformPlanetLayer, ThisWillNotAffectLayer, CannotAcceptQuestFromLayer, "
              "CantStartRitualLayer, WorldSelectLayer, TransportPodDestinationNoPath; CannotFunctionOnLayer"),
    EntityRule(
        group="PreceptDef",
        tag_regex=r"IdeoRole_.*?\.label$",
        forms=Form.CASE,
        usage="Ideology leader title: rules [asker_faction_leaderTitle]/[enemyFaction_leaderTitle] in QuestScriptDef (Royalty)"),
    EntityRule(
        group="RoomRoleDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: CleanRoom, NotInRoomRole; rule [altarRoomLabel] (worship room)"),
    EntityRule(
        group="RoyalTitleDef",
        tag_regex=r"\.(label|labelFemale)$",
        forms=Form.CASE | Form.PLURAL,
        usage="Case: Keyed {TITLE} in LetterGainedRoyalTitle, Reward_Title, PsycastIsIllegal, RequestChangeRoyalHeir, QuestThroneRoomRequirementsUnsatisfied... "
              "Plural: {TITLE} in LetterLawViolationDetectedForbiddenThingUse"),
    EntityRule(
        group="ScenarioDef",
        tag_regex=r"\.(xenotypeCounts|mutantCounts)\.\d+\.description$",
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="The scenario's xenotypeCounts/mutantCounts description is substituted into {KINDLABEL} of the PawnCount key (nested lookup)"),
    EntityRule(
        group="SitePartDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: ApproachSite, ApproachingSite, {CAMP_label} in MessageCampDetected; DefInjected SitePartDef.approachOrderString/approachingReportString"),
    EntityRule(
        group="SkillDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: PassionModAdd, PassionModDrop, {SKILL} in DeathrestLostSkill; DefInjected GeneTemplateDef Aptitude*.description"),
    EntityRule(
        group="StyleCategoryDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: OverriddenByStyle"),
    EntityRule(
        group="TerrainDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: MessageCannotBePlacedOn"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"^(?!Filth_)\w+\.label$",
        forms=Form.COUNTED,
        usage="The most common entity. Case: Keyed RecipeMake, RemoveSliderText, CorpseLabel, MeatLabel, {0} in SourceToolLabel, {AMMO_label} in Reload*, and many others. "
              "Plural case: nested lookup {0} in ItemQuantityTooltip, TileMutatorDef PlantGrove/WildPlants/WildTropicalPlants.description; "
              "code: {ANIMALDEF_labelPlural} in PenCapacityDesc, {BUILDING_labelPlural} in CannotAssignBedCannotBindToMoreBuildings, {0} in DeepDrillExhausted, CommandAutoLoad, LoadTransporters; "
              "Pluralize(label, count): plant count in growing zone inspect string, building counts in mech cluster quest description"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"^Filth_\w+\.label$",
        forms=Form.CASE,
        usage="Filth: same places as other ThingDef labels, but never put into the plural"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"\.meatLabel$",
        forms=Form.CASE,
        usage="Label of generated meat: declined in the same places as ThingDef.label (recipes, {TargetA}, FloatMenu etc.)"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"\.comps\.\w+\.chargeNoun$",
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="Keyed: {CHARGENOUN} in Stat_Thing_ReloadPerCharge_Name/_Desc; {CHARGENOUN_plural} in Stat_Thing_Reload* and StatsReport_ReloadRemainingChargesMultipler"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"\.comps\.CompBiosculpterPod_\w+\.label$",
        forms=Form.CASE,
        usage="Biosculpter cycle: {CYCLE} in Biosculpter*Message, BiosculpterPodCycleStandby, OnCompletionOfCycle, BiosculpterNoCoditionsToHeal; "
              "{0} in BiosculpterPodCycleCommand, BiosculpterCannotStartCycle, EnterBiosculpterPod"),
    EntityRule(
        group="ThingDef",
        tag_regex=r"\.tools\.\w+\.label$",
        forms=Form.CASE,
        usage="Attack \"tool\" label; goes to {1} of SourceToolLabel and to [TOOL_label] in combat logs, can add lookup there"),
    EntityRule(
        group="ToolCapacityDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="No lookup currently. Can add it for combat logs"),
    EntityRule(
        group="WeaponTraitDef",
        tag_regex=r"\.abilityProps\.chargeNoun$",
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="Same as ThingDef chargeNoun"),
    EntityRule(
        group="WorldObjectDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE,
        usage="Keyed: VisitEscapeShip, VisitPeaceTalks, CaravanVisiting, LetterCaravanEnteredMap ({1_definite}), LetterLabelCaravanEnteredMap, GiveToCaravan"),
    EntityRule(
        group="XenotypeDef",
        tag_regex=MAIN_LABEL,
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="Keyed: {KINDLABEL} in PawnCount (nested lookup for the plural)"),

    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Animal$",
        forms=Form.CASE,
        usage="Keyed: CommandBedSetOwnerDesc (bed for an animal)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^CaravanLeaderCaravanName$",
        forms=Form.CASE,
        usage="Keyed: GiveToCaravan (caravan name \"Name's caravan\")"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^NamedXenogerm$",
        forms=Form.CASE,
        usage="Keyed: InspectGenesDesc ({0_labelShort} of a xenogerm)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^(GenepackPlural|XenotypeName)$",
        forms=Form.CASE,
        usage="Keyed: CannotSaveXenogermTemplate"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Slave$",
        forms=Form.CASE,
        usage="Keyed: RemainX, LetterChildLegalStatus ({0_legalStatus})"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Colonist$",
        forms=Form.COUNTED,
        usage="Keyed: RemainX, LetterChildLegalStatus ({0_legalStatus}). "
              "Counted: Pluralize(Colonist, count) for a mutant count without description -> {KINDLABEL} in PawnCount"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^AreaLower$",
        forms=Form.CASE,
        usage="Keyed: {1} in CannotGenericWork, PrioritizeGeneric, UsingVerb; DefInjected JobDef.reportString ({TargetA} when the target is a cell)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Quadrum(Aprimay|Jugust|Septober|Decembary)$",
        forms=Form.CASE,
        usage="Keyed: {1} in DateReadout, FullDate, SeasonFullDate (Dates.xml)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Season(Permanent)?(Spring|Summer|Fall|Winter)$",
        forms=Form.CASE,
        usage="Keyed: {1} in SeasonFullDate (Dates.xml)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Location$",
        forms=Form.CASE,
        usage="Label of a cell target (TargetInfo.Label): Keyed {TARGETLABEL} in DoWorkAtThing, {1} in UsingVerb"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^(AnimalsLower|RelicLower|RelicsLower|ItemsLower|People)$",
        forms=Form.CASE,
        usage="Keyed: {1} in ChooseThingsDesc, MessageNewColonyMax"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^(Male|Female|All)$",
        forms=Form.CASE | Form.PLURAL_CASE,
        usage="The plural form is declined (nested lookup): {GENDER} in PreceptDef ApparelDesired_*.description (All for Gender.None), "
              "{0} in GameConditionDef PsychicSuppression.description/letterText (Male/Female only)"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^(FertilityLower|TemperatureLower|LightLower|FleshConsumption)$",
        forms=Form.CASE,
        usage="Keyed: StatsReport_MultiplierFor"),
    EntityRule(
        group=KEYED_GROUP,
        tag_regex=r"^Deity$",
        forms=Form.COUNTED,
        usage="Counted, Pluralize(Deity, count): {DEITYNOUN} in DeitiesRequired"),
]
