# Источники аргументов `lookup` для таблиц Case и Plural

Источник подставляемых значений найден по декомпилированному коду (`.Decompiled`). Пути к местам вызова указаны относительно `.Decompiled/`.

Всего в XML найдено 105 уникальных пар «таблица — аргумент».

## Как разрешаются подсвойства аргументов

Логика находится в `Verse/GrammarResolverSimple.cs:306-1000`. В русском языке нет артиклей, поэтому `_definite`, `_indefinite` и голый `{X}` дают тот же текст, что и `label`.

| Объект | Символ | Что подставляется |
|---|---|---|
| Def | `{X}`, `{X_label}` | `def.label` |
| Def | `{X_labelPlural}` | `Pluralize(def.label)`; для PawnKindDef — `labelPlural` или `Pluralize(label)` |
| Thing | `{X}`, `_label`, `_definite` | `Thing.Label` = `LabelNoCount` + ` xN` (если стопка больше 1) |
| Thing | `_labelShort` | `Thing.LabelShort` = `LabelNoCount`: `ThingDef.label` (или `ThingStyleDef.overrideLabel`), с материалом через Keyed `ThingMadeOfStuffLabel` и суффиксом `(качество, HP%)`, но без количества |
| Pawn | `{X}`, `_labelShort`, `_definite` | короткое имя; у безымянных — `KindLabel` |
| Pawn | `_label` | имя + `", титул"`; у безымянных — `KindLabel` |
| Pawn | `_kindBase` | `PawnKindDef.labelMale`/`labelFemale`, иначе `label` |
| Pawn | `_legalStatus` | Keyed `Slave`, иначе `FactionDef.pawnSingular`, иначе Keyed `Colonist` |
| Pawn | `_bestRoyalTitleIndef` | `RoyalTitleDef.labelFemale` для женщин или `label` |
| Corpse | любой | Keyed `DeadLabel` с меткой пешки |
| Faction | `_pawnsPlural` / `_royalFavorLabel` | `FactionDef.pawnsPlural` / `FactionDef.royalFavorLabel` |
| Faction | `{X}` | `Faction.Name` |
| WorldObject | `_label`, `_definite` | Settlement: имя поселения. Site: `customLabel`, иначе Keyed `PreciousLumpLabel` (вокруг `ThingDef.label`), иначе `SitePartDef.label`. Остальные: `WorldObjectDef.label` |
| string | `_plural` | `Pluralize(string)` |

**`KindLabel`** (`GenLabel.BestKindLabel`). У нечеловеческих пешек это `PawnKindDef.lifeStages[].label`/`labelMale`/`labelFemale`. У людей — `PawnKindDef.label`/`labelMale`/`labelFemale`.

**`GetLabelFor` / `GetLabelCapFor` для RoyalTitleDef** возвращают `labelFemale` для женщин, если он задан, иначе `label`.

---

## Сводка: типы дефов и поля

### Предметы и постройки
- `ThingDef.label`. Это основной источник: предметы, постройки, растения, ресурсы, лекарства, шаттл, порталы, транспортёры, призыватель группы боссов. Сюда же относится `ThingDef.label` расы для `ANIMALDEF`, трупа и мяса.
- Поля компонентов внутри `ThingDef.comps`:
  - `chargeNoun` из `CompProperties_ApparelReloadable`/`CompProperties_ApparelVerbOwnerCharged` и `CompProperties_EquippableAbilityReloadable`;
  - `label` циклов биоскульптора (`CompProperties_BiosculpterPod_*Cycle`, аргумент `CYCLE`);
  - `fuelFilter.customSummary` из `CompProperties_Refuelable` (аргумент `FUEL`).
- `ThingDef.stuffProps.stuffAdjective` и `ThingStyleDef.overrideLabel` попадают в составную метку `Thing.Label`.
- `ThingCategoryDef.label` (через `FUEL`).
- `TerrainDef.label`.
- `OrderedTakeGroupDef.label` (через `{1_plural}`).

### Пешки
- `PawnKindDef.label`, `labelMale`, `labelFemale`, `labelPlural`.
- `PawnKindDef.lifeStages[].label`, `labelMale`, `labelFemale`.
- `XenotypeDef.label`, `MutantDef.label` (в `PawnCount`).
- `ScenarioDef.xenotypeCounts[].description`, `ScenarioDef.mutantCounts[].description`.

### Здоровье
- `HediffDef.label`, включая `stages[].overrideLabel`.
- `BodyPartDef.label`, `BodyDef.customLabel`.
- `ChemicalDef.label`.
- `PawnCapacityDef.label`.
- `MentalStateDef.label`.
- `DamageDef.label`.
- `GeneDef.label`.

### Фракции и Royalty
- `FactionDef.pawnsPlural`, `pawnSingular`, `royalFavorLabel`, `leaderTitle`, `leaderTitleFemale`.
- `RoyalTitleDef.label`, `labelFemale`.
- `AbilityDef.label`.
- `VerbProperties.label` (в `UsingVerb`).

### Мир и карта
- `SitePartDef.label`.
- `WorldObjectDef.label`.
- `PlanetLayerDef.label`.
- `MapGeneratorDef.label`.
- `RoomRoleDef.label`.
- `GameConditionDef.label`.

### Навыки и Ideology
- `SkillDef.label`, `SkillDef.skillLabel`.
- `MemeDef.label`, `MemeDef.worshipRoomLabel`.
- `PreceptDef.label` (`IdeoRole_Leader`).
- `IssueDef.label`.
- `StyleCategoryDef.label`.

### Правила грамматики (не таблица Case, для справки)
- `SkillDef.generalRules`, `ResearchProjectDef.generalRules`, `QuestScriptDef.questSubjectRules` (ключевое слово `subject`). Используются для `[subject_primary]`/`[subject_secondary]` в таблице `SkillDef_subject`.
- `LeaderTitleMaker_Astropolitan/Corunan/Rustican/Kriminul/Sophian` (`r_leaderTitle`). Это источник сгенерированного титула лидера в `[*_leaderTitle]`.

## Сводка: keyed-строки, которые приходят в аргумент

- **Люди и пол:** `Male`, `Female`, `All`, `Animal`, `Colonist`, `Slave`, `None`, `People`.
- **Даты:**
  - `QuadrumAprimay`, `QuadrumJugust`, `QuadrumSeptober`, `QuadrumDecembary` и их варианты `_Short`;
  - `SeasonSpring`, `SeasonSummer`, `SeasonFall`, `SeasonWinter`, `SeasonPermanentSummer`, `SeasonPermanentWinter`.
- **Множители:** `FleshConsumption`, `FertilityLower`, `TemperatureLower`, `LightLower` (в `StatsReport_MultiplierFor`).
- **Цели и места:** `DeadLabel`, `AreaLower`, `UnknownLower`, `Location`, `AnElectricalConduit`.
- **Списки при выборе вещей для новой колонии:** `AnimalsLower`, `RelicLower`, `RelicsLower`, `ItemsLower`.
- **Причины:** `IncapableOfCapacity`, `NoCommsTarget`, `CryptosleepCasketGuestsNotAllowed`, `NoGenepacksAvailable`, `NoPath` (в `CannotUseReason`); `GenepackPlural`, `XenotypeName` (в `CannotSaveXenogermTemplate`); `UsableIngredients` (в `FUEL`).
- **Составные строки** (ключ плюс подставленное значение, целиком в таблицу не попадут):
  - `ThingMadeOfStuffLabel`, `QualityCategory_*`, `WornByCorpseChar`;
  - `PreciousLumpLabel`, `CaravanLeaderCaravanName`;
  - `SomeonesRoom`, `CouplesRoom`;
  - `TitleOfFaction`, `NamedXenogerm`, `WearingDesiredApparelMulti`, `AND`.

## Значения не из дефов (в Case.txt их не внести)

- Имена пешек.
- Названия поселений и караванов (сгенерированные или заданные игроком), `Faction.Name`.
- `Site.customLabel`.
- То, что генерирует идеология: названия прецептов, название храма (`overriddenWorshipRoomLabel`), титул лидера.
- Метки генпаков.
- `Hediff.sourceLabel`.
- `Thing.Label` с суффиксами ` xN` и `(качество)`. Это касается `{X_label}`, `{TargetA}`/`{TargetB}` в `JobDef.reportString`, `CompUsable.useLabel` и `{1}` в `TargetedTantrum`.
- Строки вида `"5x серебро"` (`GiveItemsTo`, `CannotGiveItemsTo`) и `"label xN"`.

## Ошибки и мёртвые ключи

- **`CaptureLower`** (`Core/Keyed/FloatMenu.xml:221`) использует `{1_labelShort}`, но код передаёт только `{0}` (`RimWorld/FloatMenuOptionProvider_CaptureEntity.cs:32,45`). Нужно заменить на `{0_labelShort}`.
- **Ключи без вызова в коде:** `Arrest`, `GeneratesResourcesEvery`, `GoodwillChangedReason_UsedAbility`, `GoodwillChangedReason_UsedItem`, `GoodwillChangedReason_UsedForbiddenThing`, `LetterFoundPreciousLump`, `MechAssemblyCompleteIn`, `MonumentOverlapsBuilding`, `MessageInsectTameDesignated`, `CannotDisconnectMech`, `EnterSubcoreScanner`, `CannotPickUpSome`, `MessageDefendersAttacking`. Вместо `MessageDefendersAttacking` игра использует `FactionDef.messageDefendersAttacking`.
- **Скорее всего не показываются в игре:**
  - `LetterLawViolationDetectedForbiddenThingUse`: его вызывает только `Notify_ImplantUsed`, а этот метод нигде не вызывается.
  - `IncidentDef CaravanDemand.letterText`: поле устарело, игра берёт текст из keyed `CaravanDemand`.
  - `JobDef HaulToPortal/HaulToTransporter.reportString`: игра выводит keyed `ReportHaulingTo`/`ReportHaulingToGrave`.
- **`[animal]` и `[tool]`** в `InteractionDef` определены только в самом переводе (`Biotech/DefInjected/InteractionDef/Interactions_Social.xml`). Их значения — литералы из того же файла.
- **`PreceptDef ApparelDesired_*`, `{GENDER}`:** кроме `Male`/`Female`, может прийти `All` (для `Gender.None`).

---

## Подробно: Keyed, позиционный `{0}` (Core)

| Ключ | Источник | Место вызова |
|---|---|---|
| AbandonSliderText | Thing.LabelNoCount; TransferableImmutable.Label | RimWorld.Planet/CaravanAbandonOrBanishUtility.cs:70,98 |
| AllColonistsWithSkillHaveDisabledConstructingTip | FactionDef.pawnsPlural (игрок) | RimWorld/Designator_Build.cs:663 |
| AlreadyHasHediff | HediffDef.label | RimWorld/CompUseEffect_AddHediff.cs:18 |
| ApproachSite / ApproachingSite | Site.Label | RimWorld.Planet/Site.cs:140,142 |
| Arrest | не найден | — |
| AttackAndDropAtEdge / AttackAndDropInCenter | Settlement.Label (имя или WorldObjectDef.label) | RimWorld.Planet/TransportersArrivalAction_AttackSettlement.cs:87,91 |
| AttackSettlement | Settlement.Label | RimWorld.Planet/CaravanArrivalAction_AttackSettlement.cs:11,64 |
| AttackShuttle | Settlement.Label | RimWorld.Planet/Settlement.cs:424 |
| CannotEnterPortal | Thing.Label портала | RimWorld/FloatMenuOptionProvider_EnterMapPortal.cs:28,35 |
| CannotEquip / Equip | Thing.LabelShort оружия | RimWorld/FloatMenuOptionProvider_Equip.cs:25-54; RimWorld/Building_OutfitStand.cs:717-746 |
| CannotFunctionOnLayer | PlanetLayerDef.label | RimWorld/CompMannable.cs:50,70; RimWorld/CompPowerPlantWind.cs:203 |
| CannotHack / Hack | Thing.Label | RimWorld/CompHackable.cs:317-375; RimWorld/FloatMenuOptionProvider_HackAncientTerminal.cs:30 |
| CannotPlaceMonumentOver | Thing.LabelCap постройки | RimWorld/PlaceWorker_MonumentMarker.cs:76,86 |
| CannotRepair | Thing.Label | RimWorld/FloatMenuOptionProvider_DraftedRepair.cs:35 |
| CannotTend / Tend | Pawn: имя или PawnKindDef | RimWorld/FloatMenuOptionProvider_DraftedTend.cs:40-140 |
| CannotUseAbility | AbilityDef.label | RimWorld/AbilityUtility.cs:260; RimWorld/Verb_CastAbility.cs:90,107; CompAbilityEffect_* |
| CannotUseReason | Keyed: IncapableOfCapacity (+PawnCapacityDef.label), NoCommsTarget, CryptosleepCasketGuestsNotAllowed, NoGenepacksAvailable, NoPath | RimWorld/Building_CommsConsole.cs:64,68 и др. |
| CannotUseReason_PocketMap | MapGeneratorDef.label | RimWorld/Ability.cs:176; RimWorld/CompApparelVerbOwner.cs:142 |
| CaravanEntering / EnterMap | MapParent.Label | RimWorld.Planet/CaravanArrivalAction_Enter.cs:10-73 |
| CaravanItemIsUnreachableSingle | ThingDef.label | RimWorld/Dialog_FormCaravan.cs:824 |
| CaravanVisiting | Settlement.Label; WorldObjectDef.label | RimWorld.Planet/Caravan.cs:651 и др. |
| CleanRoom | RoomRoleDef.label; Ideo.WorshipRoomLabel; Keyed SomeonesRoom/CouplesRoom | RimWorld/FloatMenuOptionProvider_CleanRoom.cs:45 |
| CommandBedSetOwnerDesc | FactionDef.pawnSingular или Keyed Animal | RimWorld/CompAssignableToPawn_Bed.cs:37 |
| CommandEnterPortalDesc / EnterPortal / EnteringPortal / UnableToEnterPortal | Thing.Label портала | RimWorld/MapPortal.cs:51,55,296; RimWorld/JobDriver_EnterPortal.cs:46 |
| CommandUnloadDesc | Thing.LabelShort транспортёра | RimWorld/CompTransporter.cs:366 |
| CommandViewPocketMapDesc / Label, ExitPortal | MapGeneratorDef.label | RimWorld/MapPortal.cs:313,314; RimWorld/PocketMapExit.cs:16 |
| ConfirmAbandonItemDialog | Thing.Label / метка с количеством | RimWorld.Planet/CaravanAbandonOrBanishUtility.cs:23,48 |
| ConfirmRemoveItemDialog | ThingDef.label или Pawn.LabelShortCap | RimWorld/ITab_ContentsBase.cs:121; RimWorld/ITab_Pawn_FormingCaravan.cs:403 |
| CorpseDesc / CorpseLabel | ThingDef.label расы | RimWorld/ThingDefGenerator_Corpses.cs:121,122 |
| DeepDrillExhausted | Pluralize(ThingDef.label) ресурса | RimWorld/CompDeepDrill.cs:87 |
| DrugEffectMultiplier | ChemicalDef.label | Verse/HediffComp_DrugEffectFactor.cs:17 |
| FoodBelowTitleRequirements | RoyalTitleDef.label/labelFemale | RimWorld/FloatMenuOptionProvider_Ingest.cs:62 |
| GeneratesResourcesEvery | не найден | — |
| GiveToCaravan | Caravan.Label (Keyed CaravanLeaderCaravanName / имя от игрока / WorldObjectDef.label) | RimWorld.Planet/TransportersArrivalAction_GiveToCaravan.cs:67 |
| GoodwillChangedReason_UsedAbility | не найден | — |
| LetterFoundPreciousLump | не найден | — |
| LetterLabelDrugBinge | ChemicalDef.label | Verse.AI/MentalState_BingingDrug.cs:30 |
| LetterLabelNewlyAddicted | ChemicalDef.label | RimWorld/CompDrug.cs:34 |
| LetterTransportPodsLandedInEnemyBase | Settlement.Label | RimWorld.Planet/TransportersArrivalAction_AttackSettlement.cs:57 |
| LoadTransporters | Thing.Label или Pluralize(Thing.Label) | RimWorld/Dialog_LoadTransporters.cs:248 |
| MeatLabel | ThingDef.label расы | RimWorld/ThingDefGenerator_Meat.cs:116 |
| MechAssemblyCompleteIn | не найден | — |
| MessageCannotBePlacedOn | TerrainDef.label | RimWorld/PlantUtility.cs:124 |
| MessageCantLoadMoreIntoPortal | Thing.Label портала | RimWorld/MapPortal.cs:145 |
| MessageConstructionFailed | BuildableDef.label (+материал) | RimWorld/Frame.cs:435 |
| MessageMiscarriedPoorHealth / Starvation | имя пешки (+PawnKindDef.label) | Verse/Hediff_Pregnant.cs:103,114 |
| MessageNoColonistCanAcceptQuest | FactionDef.pawnsPlural | RimWorld/MainTabWindow_Quests.cs:1472 |
| MessageRoofIncompatibleWithPlant | Thing.Label растения | RimWorld/Designator_AreaBuildRoof.cs:50 |
| MissingMedicalBillIngredient | ThingDef.label | RimWorld/HealthCardUtility.cs:339 |
| MissingPartWithLabel | BodyPartRecord.Label (customLabel / BodyPartDef.label) | RimWorld/BillUtility.cs:373 |
| MonumentAdjacentToBuilding | Thing.LabelCap | RimWorld/PlaceWorker_MonumentMarker.cs:98 |
| MonumentOverlapsBuilding | не найден | — |
| NoColonistWithAllSkillsForConstructing / NoColonistWithSkillTip | FactionDef.pawnsPlural | RimWorld/Designator_Build.cs:620,658 |
| NoItemReserved / NoItemReservedOrReachable | ThingDef.label (Shard) | RimWorld/CompGoldenCube.cs:199,204 |
| NoSubject | ThingDef.label | CallBossgroupUtility.cs:36 |
| NotInRoomRole | RoomRoleDef.label | RimWorld/CompReportWorkSpeed.cs:69 и др. |
| PawnsKilled | PawnKindDef.labelPlural / Pluralize(label) | RimWorld/QuestPart_PawnsKilled.cs:21 |
| PreciousLumpLabel | ThingDef.label | RimWorld.Planet/Site.cs:51 |
| RecipeAdminister / RecipeAdministerJobString | ThingDef.label | RimWorld/RecipeDefGenerator.cs:133,134 |
| RecipeMake / RecipeMakeJobString | ThingDef.label (+ xN); имя Precept_ThingStyle | RimWorld/RecipeDefGenerator.cs:46,52; RimWorld/Bill.cs:83,95 |
| RecipeMakeDescription | список ThingDef.label через запятую | RimWorld/RecipeDefGenerator.cs:82 |
| RemovePart | Hediff.Label (HediffDef.label / overrideLabel) | RimWorld/Recipe_RemoveBodyPart.cs:105 |
| RemoveSliderText | ThingDef.label | RimWorld/ITab_ContentsBase.cs:109 |
| RepairThing | Thing.Label; Pawn.LabelShort механоида | RimWorld/FloatMenuOptionProvider_DraftedRepair.cs:37; RimWorld/FloatMenuOptionProvider_Mechanitor.cs:84 |
| RequiredCapacity | PawnCapacityDef.label | RimWorld/CompPushable.cs:41 |
| SelectedCharacterMustBeCapableOf | SkillDef.skillLabel | RimWorld/Page_ConfigureStartingPawns.cs:73 |
| ShortCircuit / ShortCircuitStartedFire | Thing.Label или Keyed AnElectricalConduit | RimWorld/ShortCircuitUtility.cs:63,67 |
| SourceToolLabel | Hediff.sourceLabel | Verse/Hediff_Injury.cs:68,72 |
| StatsReport_MultiplierFor | Keyed FleshConsumption/FertilityLower/TemperatureLower/LightLower; GameConditionDef.label; ThingDef.label; HediffDef.label | RimWorld/Plant.cs:312-328 и др. |
| StruckMineable | ThingDef.label | RimWorld/MineStrikeManager.cs:41 |
| TooCloseToOtherSeedPlantCell | Thing.GetCustomLabelNoCount | RimWorld/CompPlantable.cs:270 |
| TradeWith | Settlement.Label; «имя, TraderKindDef.label» | RimWorld.Planet/CaravanArrivalAction_Trade.cs:67; RimWorld/FloatMenuOptionProvider_Trade.cs:56 |
| TransporterItemIsUnreachableSingle / TransporterSingleItemIsUnreachableSingle | ThingDef.label | RimWorld/Dialog_LoadTransporters.cs:701,705 |
| UseGizmoTooltip | ThingDef.label | RimWorld/CompUsable.cs:151 |
| UsingVerb / UsingVerbNoTarget | VerbProperties.label или AbilityDef.label | Verse.AI/JobDriver_CastVerbOnce.cs:14; Verse.AI/JobDriver_CastAbility.cs:42 |
| VisitEscapeShip / VisitPeaceTalks | WorldObjectDef.label | RimWorld.Planet/CaravanArrivalAction_VisitEscapeShip.cs:10; …VisitPeaceTalks.cs:10 |
| VisitSettlement | Settlement.Label | RimWorld.Planet/CaravanArrivalAction_VisitSettlement.cs:10 |
| CannotGenericAlreadyAm(Custom) — таблица Imperfect | WorkGiverDef.gerund или Keyed ClearingSandGerund/Burying/HarvestGerund/CutGerund/DoWorkAtThing/ReleasingEntity | RimWorld/FloatMenuOptionProvider_WorkGivers.cs:163 |

## Подробно: Keyed `{0}`, `{0_label}`, `{0_labelShort}` (DLC и Core)

| Ключ | Аргумент | Источник | Место вызова |
|---|---|---|---|
| CannotEnterBuilding | 0_labelShort | ThingDef.label постройки | RimWorld/Building_GeneExtractor.cs:332 и др. |
| CarryToSpecificThing | 0_labelShort | Thing.LabelNoCount (кровать, капсула) | RimWorld/FloatMenuOptionProvider_CarryDeathrestingToCasket.cs:44 |
| InspectGenesDesc | 0_labelShort | метка генпака; Keyed NamedXenogerm + имя ксенотипа | RimWorld/GeneSetHolderBase.cs:21 |
| CannotCarry / Carry | 0_labelShort | Pawn | RimWorld/FloatMenuOptionProvider_CarryPawn.cs:33-39 |
| CannotPlantThing | 0_labelShort | Thing.LabelNoCount | RimWorld/CompPlantable.cs:234-280 |
| InContainer | 0_labelShort | Thing.LabelNoCount контейнера | Verse.AI/JobDriver_Carried.cs:49 |
| MessageActivationCanceled | 0_labelShort | Thing.LabelNoCount | RimWorld/CompInteractable.cs:163 |
| MessageHackableUnlocked | 0_labelShort | Thing.LabelNoCount | RimWorld/CompHackable.cs:286 |
| LetterTextArchonexusStructureResearched | 0_labelShort | ThingDef.label | RimWorld.QuestGen/QuestNode_Root_ArchonexusVictory_Cycle.cs:110 |
| CannotLoadIntoShuttle | 0_labelShort | Thing.LabelNoCount шаттла | FloatMenuOptionProvider_CarryToShuttle.cs:42 |
| AddictionChanceFactor, AddictionImmune, OverdoseChanceFactor, ToleranceBuildupFactor | 0_label | ChemicalDef.label | Verse/GeneDef.cs:494-507 |
| GeneOverdoseFactor/Immune, GeneToleranceBuildupFactor/Immune | 0_label | ChemicalDef.label | RimWorld/GeneDefGenerator.cs:124,128 |
| MustNotBePlacedCloseToAnother, MessageBuildingRequiresAdjacentWalls | 0_label | ThingDef.label | RimWorld/PlaceWorker_BandNode.cs:21; RimWorld/PlaceWorker_MultiCellDoor.cs:26 |
| PassionModAdd / PassionModDrop | 0_label | SkillDef.label | Verse/GeneDef.cs:378,381 |
| AdjacentSowBlocker, BlockedBy, TooCloseToOtherPlant | 0_label | Thing.Label (может быть Pawn) | RimWorld/CompPlantable.cs:248-280 и др. |
| CancelPlantThing(Desc), PlantThing(Desc) | 0_label | ThingDef.label растения | RimWorld/CompPlantable.cs:35-50 |
| CannotOpen / Open | 0_label | Thing.Label | Building_Crate.cs:107-135; FloatMenuOptionProvider_OpenThing.cs:22-32 |
| CannotPlaceIn / PlaceIn | 0_label | Pawn или Corpse | FloatMenuOptionProvider_CarryingPawn.cs; FloatMenuOptionProvider_HandleCorpse.cs:27 |
| CommandSelectCarriedThing / ContainerThing / StoredThing | 0_label | Thing.Label | RimWorld/ContainingSelectionUtility.cs; RimWorld/Building_Storage.cs:251 |
| LetterLabelCaravanEnteredMap | 0_label | WorldObject.Label | RimWorld.Planet/CaravanArrivalAction_Enter.cs:46 и др. |
| MessageNeedRoyalTitleToCallWithShip | 0_label | RoyalTitleDef.label | RimWorld/FactionUtility.cs:40 |
| CannotBeWornWith | 0_label | ThingDef.label одежды | RimWorld/PreceptApparelRequirement.cs:64 |
| CompUsable.useLabel (ThingDef) | 0_label | Thing.Label (с xN) | RimWorld/CompUsable.cs:69 |
| ExtractBioferrite | 0 | Pawn.LabelShort сущности | RimWorld/WorkGiver_ExtractBioferrite.cs:41 |
| AlertWarqueenHasLowResources | 0 | PawnKindDef.label | RimWorld/Alert_WarqueenHasLowResources.cs:30 |
| CannotControlMech, ControlMech, CannotRepairMech, DisconnectMech | 0 | Pawn.LabelShort механоида | FloatMenuOptionProvider_Mechanitor.cs:37-81 |
| CannotDisassembleMech, DisassembleMech, ConfirmDisassemblingMech | 0 | Pawn.LabelCap механоида | FloatMenuOptionProvider_Mechanitor.cs:55-67 |
| CannotDisconnectMech, EnterSubcoreScanner | 0 | не найден | — |
| CannotSaveXenogermTemplate | 0 | Keyed GenepackPlural / XenotypeName | RimWorld/CustomXenogermUtility.cs:14,18 |
| CannotSummon, Summon, ReadyToSummonThreat, LetterLabelBossgroupArrived/Summoned | 0 | PawnKindDef.label босса | Command_CallBossgroup.cs; RimWorld.QuestGen/QuestNode_Root_Bossgroup.cs:90,91 |
| CommandAutoLoad | 0 | Pluralize(ThingDef.label) | RimWorld/CompAtomizer.cs:73 |
| DropThingBandwidthApparel | 0 | Thing.LabelShort | MechanitorUtility.cs:226 |
| EnterBuilding | 0 | Thing.Label постройки | Building_GeneExtractor.cs:338 и др. |
| FertilizeThing | 0 | Thing.Label яйцеклетки | RimWorld/HumanOvum.cs:118 |
| GeneDefChemicalNeedDurationDesc | 0 | ChemicalDef.label | Verse/Hediff_ChemicalDependency.cs:77 |
| ImplantFailedMessage / ImplantSurgeryConfirm | 0 | Thing.Label эмбриона | RimWorld/Recipe_ImplantEmbryo.cs:34; RimWorld/HumanEmbryo.cs:207 |
| MechCarrierAutofillDesc | 0 | ThingDef.label расы механоида | RimWorld/MechCarrierGizmo.cs:90 |
| MechCarrierRelease | 0 | PawnKindDef.labelPlural | RimWorld/CompMechCarrier.cs:161 |
| MessageGeneMissingPrerequisite | 0 | GeneDef.label | Dialog_CreateXenotype.cs:377 |
| NoPowered/NoReachable/NoReservableBossgroupCaller, SubcoreScannerStartDesc | 0 | ThingDef.label | CallBossgroupUtility.cs:49-77; Building_SubcoreScanner.cs:482 |
| RemainX | 0 | Pawn.LegalStatus (Keyed Slave / FactionDef.pawnSingular / Keyed Colonist) | ChoiceLetter_BabyToChild.cs:68,72 |
| BiosculpterCannotStartCycle, BiosculpterPodCycleCommand, EnterBiosculpterPod | 0 | label цикла биоскульптора | RimWorld/CompBiosculpterPod.cs:485,658,695 |
| CannotGiveItemsTo / GiveItemsTo | 0 | строка «Nx ThingDef.label» | RimWorld/GiveItemsToPawnUtility.cs:61,72 |
| ConfirmHackEnemyTerminal | 0 | ThingDef.label | FloatMenuOptionProvider_HackAncientTerminal.cs:32 |
| IdeoBuildingMissingDesc | 0 | имя прецепта | RimWorld/Alert_IdeoBuildingMissing.cs:102 |
| LetterTextSpacedroneHacked | 0 | ThingDef.label | RimWorld.QuestGen/QuestNode_Root_Hack_Spacedrone.cs:106 |
| OverriddenByStyle | 0 | StyleCategoryDef.label | RimWorld/IdeoUIUtility.cs:941 |
| RitualOutcomeBlockedNoPower | 0 | Thing.LabelShort | RimWorld/RitualOutcomeComp_RitualTargetDefs.cs:99 |
| PsycastNeurotrainerUseLabel | 0 | AbilityDef.label | RimWorld/ThingDefGenerator_Neurotrainer.cs:27 |
| RecruitmentResistanceRoyalTitleOffset, WorkDisabledByRoyalTitle | 0 | RoyalTitleDef.label/labelFemale | RimWorld/ITab_Pawn_Visitor.cs:249; Verse/Pawn.cs:4449 |
| ShuttleCannotLand_Unaffordable | 0 | ThingDef.label шаттла | RimWorld/RoyalTitlePermitWorker_CallShuttle.cs:246 |
| ItemQuantityTooltip (Plural) | 0 | GenLabel.ThingLabel (с материалом и качеством, без количества) | RimWorld/Dialog_ChooseThingsForNewColony.cs:522,590 |

## Подробно: Keyed `{0_…}`, `{1…}`, `{2…}`, `{3}`, `{4}`

| Ключ | Аргумент | Источник | Место вызова |
|---|---|---|---|
| LetterRandomDecree | 0_bestRoyalTitleIndef | RoyalTitleDef.label/labelFemale | RimWorld/Pawn_RoyaltyTracker.cs:675 |
| LetterChildLegalStatus | 0_legalStatus | FactionDef.pawnSingular / Keyed Slave / Colonist | RimWorld/LifeStageWorker_HumanlikeChild.cs:71 |
| AlertHostilesWakingUpDesc | 0_pawnsPlural | FactionDef.pawnsPlural | RimWorld/Alert_DormanyWakeUpDelay.cs:38 |
| Reward_RoyalFavor(_ChoosePawn) | 0_royalFavorLabel | FactionDef.royalFavorLabel | RimWorld/Reward_RoyalFavor.cs:60,62 |
| LetterCaravanEnteredMap | 1_definite | WorldObject.Label | RimWorld.Planet/CaravanArrivalAction_Enter.cs:46 и др. |
| MessageMechanitorDisconnectedFromMech / LostControlOfMech | 1_kindBase | PawnKindDef.label/labelMale/labelFemale | MechanitorUtility.cs:255; RimWorld/CompOverseerSubject.cs:157 |
| CannotCarryToExit, CarryToExit(AndCapture), CarryToCryptosleepCasket, Rescue, TryToArrest, Capture | 1_labelShort | Pawn | FloatMenuOptionProvider_* |
| CannotStrip / Strip | 1_labelShort | Pawn или Corpse | RimWorld/FloatMenuOptionProvider_Strip.cs:25-31 |
| CaptureLower | 1_labelShort | **ошибка: передаётся только {0}** | RimWorld/FloatMenuOptionProvider_CaptureEntity.cs:32,45 |
| CannotPickUpSome | 1_labelShort | не найден | — |
| CannotDrop, Drop, CannotManThing, OrderManThing, CannotPickUp, PickUpCount/One/Some, ConsumeThing, ForceEquipApparel, ForceWear, ForceTargetToWear, GiveToPackAnimalCount/Some, InteractionSpotOverlaps/WillOverlap | 1_labelShort | Thing.LabelShort | FloatMenuOptionProvider_* и др. |
| FireAt, MeleeAttack(ToDeath) | 1_labelShort | Thing (обычно Pawn) | RimWorld/FloatMenuOptionProvider_DraftedAttack.cs:165-184 |
| CannotEquipApparel, CannotWear, CannotForceTargetToEquipApparel/Wear, ForceTargetToEquipApparel, (Cannot)GiveToPackAnimal(All), (Cannot)LoadIntoCaravan(All/Count/Some), (Cannot)PickUpAll, ShortCircuitRain | 1_label | Thing.Label (с xN) | FloatMenuOptionProvider_* |
| CannotPlaceIn / PlaceIn | 1_label | Thing.Label контейнера | FloatMenuOptionProvider_CarryingPawn.cs |
| FireOn | 1_label | Thing.Label или Pawn | RimWorld/Fire.cs:78 |
| ReportHauling | 1_label | Thing.Label | Verse.AI/JobDriver_HaulToCell.cs:52 |
| MaxPickUpAllowed | 1_plural | Pluralize(OrderedTakeGroupDef.label) | RimWorld/FloatMenuOptionProvider_PickUpItem.cs:41,59 |
| MechCarrierAutofillDesc, MechCarrierDesc | 1 | PawnKindDef.labelPlural | RimWorld/MechCarrierGizmo.cs:90; RimWorld/CompMechCarrier.cs:162 |
| MechCarrierDesc | 2 | PawnKindDef.label | RimWorld/CompMechCarrier.cs:162 |
| MechCarrierDesc | 4 | ThingDef.label | RimWorld/CompMechCarrier.cs:162 |
| AbilityReadyText, AbilityNeurotrainerUsed, PsycastNeurotrainerAbilityAlreadyLearned | 1 | AbilityDef.label | RimWorld/Ability.cs:876; RimWorld/CompUseEffect_GainAbility.cs:15,27 |
| CannotGenericWork, PrioritizeGeneric | 1 | Thing.Label / Corpse / Pawn / Keyed AreaLower | RimWorld/FloatMenuOptionProvider_WorkGivers.cs:135,196,200 |
| CaravanItemIsUnreachableMulti, TransporterItemIsUnreachableMulti, TransporterSingleItemIsUnreachableMulti, WouldBlockInteractionSpot, BeginLinkingRitualNeedSubplants | 1 | ThingDef.label | RimWorld/Dialog_FormCaravan.cs:828 и др. |
| DateReadout, FullDate | 1 | Keyed Quadrum* | RimWorld/GenDate.cs:179,196 |
| SeasonFullDate | 1 | Keyed Season* или Quadrum* | RimWorld/GenDate.cs:209,221 |
| ShortDate | 1 | Keyed Quadrum*_Short | RimWorld/GenDate.cs:202 |
| HealingHealHediff, LetterDisease_Blocked | 1 | HediffDef.label | Verse/HealthUtility.cs:846; RimWorld/IncidentWorker_Disease.cs:179 |
| IsReservedBy | 1 | Pawn.LabelShort | RimWorld/WorkGiver_DoBill.cs:214 |
| LetterCaravanEnteredEnemyBase | 1 | Settlement.Label | RimWorld.Planet/SettlementUtility.cs:49 |
| LetterDrugBinge, LetterNewlyAddicted, MessageNoLongerBingingOnDrug | 1 | ChemicalDef.label | Verse.AI/MentalState_BingingDrug.cs:31,45; RimWorld/CompDrug.cs:34 |
| MessageTameSuccess / MessageTameAndNameSuccess | 1 | имя животного или KindLabel | RimWorld/InteractionWorker_RecruitAttempt.cs:205,209 |
| UsingVerb | 1 | Thing.LabelCap / Keyed AreaLower / Keyed Location | Verse.AI/JobDriver_CastVerbOnce.cs:14 |
| ChooseThingsDesc, MessageNewColonyMax | 1 | Keyed AnimalsLower/RelicLower/RelicsLower/ItemsLower/People | RimWorld/Dialog_ChooseThingsForNewColony.cs:145-334 |
| LetterTextRaidSpacedrone | 1 | ThingDef.label | RimWorld.QuestGen/QuestNode_Root_Hack_Spacedrone.cs:93 |
| RoyalTitleTooltipRoyalFavorAmount | 1 | FactionDef.royalFavorLabel | RimWorld/RoyalTitleUtility.cs:297 |
| CannotGenericAlreadyAm | 2_labelShort | Thing.LabelShort или Pawn | RimWorld/FloatMenuOptionProvider_WorkGivers.cs:163 |
| TerrainCannotSupport_TerrainAffordanceFromStuff | 2_label | ThingDef.label материала | RimWorld/GenConstruct.cs:464 |
| MessageDefendersAttacking | 2 | не найден (см. FactionDef.messageDefendersAttacking) | — |
| RoyalFavorTip | 2 | FactionDef.royalFavorLabel | RimWorld/Reward_RoyalFavor.cs:21 |
| LetterBossgroupArrived | 3 | FactionDef.pawnsPlural | RimWorld.QuestGen/QuestNode_Root_Bossgroup.cs:91 |
| CaravanDemand | 4 | FactionDef.pawnsPlural | RimWorld/IncidentWorker_CaravanDemand.cs:226 |

## Подробно: Keyed с именованными аргументами

| Ключ | Аргумент | Источник | Место вызова |
|---|---|---|---|
| AbilityIdeoConvertBreakdownUsingAbility, PsylinkTooLowForGainAbility | ABILITY | AbilityDef.label | RimWorld/CompAbilityEffect_Convert.cs:86; RimWorld/CompUseEffect_GainAbility.cs:45 |
| CommandReload_NoAmmo, Reload, ReloadCannotCarryEnough, StatsReport_ReloadMarketValue | AMMO_label | ThingDef.label | RimWorld/CompApparelReloadable.cs:52 и др. |
| Reload | GEAR_labelShort | Thing.LabelShort | RimWorld/FloatMenuOptionProvider_Reload.cs:22 |
| PenCapacityDesc | ANIMALDEF_labelPlural | Pluralize(ThingDef.label расы) | Verse/AnimalPenGUI.cs:104 |
| PenFoodTab_NutritionConsumedPerDay | ANIMALDEF_label | ThingDef.label расы | Verse/PenFoodCalculator.cs:41 |
| MessageTameNoSuitablePens | ANIMAL_labelShort | Pawn | RimWorld/JobDriver_Tame.cs:46 |
| ApparelLockedCannotRecolor | APPAREL_labelShort | Thing.LabelShort | RimWorld/Dialog_StylingStation.cs:480 |
| BossWithApparel | APPAREL | список ThingDef.label через запятую (Keyed AND) | RimWorld/BossgroupDef.cs:68 |
| IdeoBuildingMissingDesc | BASEBUILDING_label | ThingDef.label | RimWorld/Alert_IdeoBuildingMissing.cs:102 |
| CannotAssignBedCannotBindToMoreBuildings | BUILDING_labelPlural | Pluralize(ThingDef.label) | RimWorld/CompAssignableToPawn_DeathrestCasket.cs:58 |
| MessageCampDetected | CAMP_label | Site.Label | RimWorld.QuestGen/QuestNode_Root_WorkSite.cs:285 |
| Stat_Thing_Reload* (6 ключей), StatsReport_ReloadRemainingChargesMultipler | CHARGENOUN, CHARGENOUN_plural | chargeNoun из CompProperties_* | RimWorld/CompProperties_ApparelReloadable.cs:54-64 и др. |
| ChemicalDependency, GeneticChemicalDependency_Label | CHEMICAL_label | ChemicalDef.label | Verse/Hediff_ChemicalDependency.cs:13; RimWorld/GeneDefGenerator.cs:156 |
| MessageCannotClaimWhen(Pawn)ThreatsAreNear | CLAIMABLE_labelShort | Thing.LabelShort | Verse/Thing.cs:1826-1862 |
| MechControllerInsideContainer | CONTAINER | Thing.Label | RimWorld/Pawn_MechanitorTracker.cs:132 |
| LetterCrafted{Masterwork,Legendary}Message(Art) | CRAFTED_labelShort | Thing.LabelShort | RimWorld/QualityUtility.cs:303-316 |
| GoodwillChangedReason_UsedForbiddenThing | CULPRIT | не найден | — |
| LetterLawViolationDetectedForbiddenThingUse | CULPRIT | violationSourceName (вероятно, мёртвый код) | RimWorld/Faction.cs:1308 |
| LetterLawViolationDetectedForbiddenThingUse | TITLE (Case и Plural) | RoyalTitleDef.label/labelFemale или Keyed None | RimWorld/Faction.cs:1306-1308 |
| Biosculpter* (5 ключей), OnCompletionOfCycle | CYCLE | label цикла биоскульптора | RimWorld/CompBiosculpterPod.cs |
| DamageFactor(Resistance/Weakness) | DAMAGE_label | DamageDef.label | Verse/HediffStatsUtility.cs:234 |
| MessageReleaseBondedAnimal, MessageSlaughteringBondedAnimal | DESIGNATED_labelShort | Pawn | RimWorld/ReleaseAnimalToWildUtility.cs:14; RimWorld/SlaughterDesignatorUtility.cs:14 |
| DescriptionIdeoWarnRoleApparelOverlapsDesiredApparel | DESIREDAPPAREL | ThingDef.label | RimWorld/Precept_Apparel.cs:185 |
| MessageAccidentalOverdose | DRUG_labelShort | Thing.LabelShort | RimWorld/CompDrug.cs:83 |
| ChangingDryadIntoType | DRYAD_labelShort / TYPE_label | Pawn / PawnKindDef.label | RimWorld/CompDryadCocoon.cs:94 |
| MessageEatenByPredator | EATEN_labelShort | Pawn | Verse/Corpse.cs:337 |
| AlertNoBabyFeederDesc | FACTION_pawnsPlural | FactionDef.pawnsPlural | RimWorld/Alert_NoBabyFeeders.cs:19 |
| AcceptRoyalFavorDesc, CommandCallRoyalAidFavorOption, PeaceTalksRoyalFavorGain, RoyalFavorDescription, RoyalTitleTooltipNextTitleFavorCost, RoyalFavorOn/Off | FACTION_royalFavorLabel | FactionDef.royalFavorLabel | RimWorld/Dialog_RewardPrefsConfig.cs:70 и др. |
| NotEnoughFavor, ReturnAllPermits_Confirm/Desc | FAVOR | FactionDef.royalFavorLabel | RimWorld/PermitsCardUtility.cs:121-132 |
| MessageFoodPoisoning | FOOD_labelShort | Thing.LabelShort | RimWorld/FoodUtility.cs:1352 |
| MessageOutOfNearbyFuelFor | FUEL | ThingFilter.Summary: customSummary / ThingDef.label / ThingCategoryDef.label / Keyed UsableIngredients | RimWorld/JobDriver_ManTurret.cs:121 |
| MessageOutOfNearbyFuelFor / ShellsFor | GUN_label | Thing.Label турели | RimWorld/JobDriver_ManTurret.cs:121,155 |
| MessageSuccessfullyRemovedHediff | HEDIFF | HediffDef.label | RimWorld/Recipe_RemoveHediff.cs:52 |
| LetterTitleInheritance_NoEffectHigherTitle / AsReplacement | HIGHERTITLE / REPLACEDTITLE | RoyalTitleDef.label/labelFemale | RimWorld/Pawn_RoyaltyTracker.cs:984,989 |
| RoyalImplantIllegalUseWarning | IMPLANT | HediffDef.label + « (Nx)» | RimWorld/CompRoyalImplant.cs:64-66 |
| MessageInsectTameDesignated | INSECT_indefinite | не найден | — |
| GoodwillChangedReason_UsedItem | ITEM_labelShort | не найден | — |
| PawnCount | KINDLABEL (Case и Plural) | PawnKindDef.label / labelPlural; XenotypeCount.description или XenotypeDef.label; MutantCount.description, MutantDef.label или Pluralize(Keyed Colonist) | RimWorld/PawnKindCount.cs:9; RimWorld/XenotypeCount.cs:14; RimWorld/MutantCount.cs:14 |
| TransportPodDestinationNoPath, WorldSelectLayer | LAYER_label | PlanetLayerDef.label | RimWorld/CompLaunchable.cs:580; RimWorld.Planet/WorldGrid.cs:785 |
| CannotAcceptQuestFromLayer, CannotPerformPlanetLayer, QuestRequiredLayer, ThisWillNotAffectLayer, CantStartRitualLayer | LAYER | PlanetLayerDef.label | RimWorld/ChoiceLetter_AcceptJoiner.cs:65 и др. |
| BossgroupWarningDialog | LEADERKIND_label | PawnKindDef.label | RimWorld/CompUseEffect_CallBossgroup.cs:61 |
| Letter(Label)BossgroupCallerUnlocked, Letter(Label)CommsConsoleSpawned | LEADER_label | PawnKindDef.label | RimWorld/CompProperties_Useable_CallBossgroup.cs:53,59 |
| LetterBossgroupCallerUnlocked, LetterCommsConsoleSpawned | PARENT_label | ThingDef.label | RimWorld/CompProperties_Useable_CallBossgroup.cs:59 |
| CannotRemoveMemeRequired(Player) | MEME | MemeDef.label | RimWorld/Dialog_ChooseMemes.cs:700,709 |
| MechControllerMentalState | MENTALSTATE_label | MentalStateDef.label | RimWorld/Pawn_MechanitorTracker.cs:138 |
| MessageTargetedInsultingSpreeChangedTarget | OLDTARGET_label, TARGET_label | Pawn | Verse.AI/MentalState_TargetedInsultingSpree.cs:24 |
| MessageTargetedTantrumChangedTarget | OLDTARGET_label, TARGET_label | Thing.Label или Pawn | Verse.AI/MentalState_TargetedTantrum.cs:26 |
| MessageMurderousRageChangedTarget | TARGET_label | Pawn | Verse.AI/MentalState_MurderousRage.cs:42 |
| MessageAnimalIsVeneratedForAllColonists | PAWNS | FactionDef.pawnsPlural | RimWorld/SlaughterDesignatorUtility.cs:41 |
| TreeBlockedByNearbyBuildingsDesc | PLANT_definite | ThingDef.label | RimWorld/CompPlantable.cs:65 |
| MessageBuildingMissingRitual, MessageRitualMissingTarget | PRECEPT | имя прецепта (генерируется или задаётся игроком; IssueDef.label) | RimWorld/Page_ConfigureIdeo.cs:91-191 |
| LetterPredatorHuntingColonist, MessagePredatorHuntingPlayerAnimal | PREY_definite | Pawn | RimWorld/JobDriver_PredatorHunt.cs:146,150 |
| MessageAttackedByPredator | PREY_labelShort | Pawn | RimWorld/JobDriver_PredatorHunt.cs:107 |
| DryadProducesResourcesDesc | RESOURCES | «ThingDef.label xN» | RimWorld/GauranlenTreeModeDef.cs:33 |
| DeepResourceRemaining, TracesOfPreciousResource | RESOURCE_label | ThingDef.label | Verse/DeepResourceGrid.cs:153; RimWorld.Planet/BasicAsteroidMapParent.cs:12 |
| DeathrestLostSkill | SKILL | SkillDef.label | RimWorld/SanguophageUtility.cs:99 |
| CannotUseDueToHediff | TARGETABLE_label | Thing.Label | RimWorld/CompTargetable.cs:155 |
| DoWorkAtThing | TARGETLABEL | Thing.Label или Pawn.LabelShort | RimWorld/WorkGiver_DarkStudyInteract.cs:19; RimWorld/WorkGiver_EntityOnPlatform.cs:18 |
| ReportExtinguishingFireOn | TARGET_labelShort | Thing.LabelShort (обычно горящая пешка) | RimWorld/JobDriver_ExtinguishSelf.cs:15 |
| OrderActivationDesc | THING_labelShort | Thing.LabelShort | RimWorld/CompInteractable.cs:298,302 |
| ReportHaulingTo, ReportHaulingToGrave | THING_label | Thing.Label | Verse.AI/JobDriver_HaulToContainer.cs:59 |
| MeditationFocusEnabledByTitle, PsycastIsIllegal, LetterGainedRoyalTitle, LetterLostRoyalTitle, LetterLabelGained/LostRoyalTitle, LetterRewardsForNewTitle, RequestChange/SetRoyalHeir, RoyalTitleTooltipHasTitle, RoyalImplantIllegalUseWarning, Reward_Title(_Label) | TITLE | RoyalTitleDef.label/labelFemale (GetLabelCapFor) | RimWorld/Pawn_RoyaltyTracker.cs:705-887 и др. |
| QuestThroneRoomRequirementsUnsatisfied, LetterTitleInheritance_* | TITLE | RoyalTitleDef.label/labelFemale (GetLabelFor) | RimWorld/QuestPart_RequirementsToAcceptThroneRoom.cs:45; RimWorld/Pawn_RoyaltyTracker.cs:984-1028 |
| BestowingCeremonyThroneroomRequirementsNotSatisfied(Short), LetterRoyalTitleCantBeInherited | TITLE | только RoyalTitleDef.label | RimWorld/JobDriver_BestowingCeremony.cs:75; RimWorld/CharacterCardUtility.cs:352 |
| RenounceTitleDescription | TITLE | Keyed TitleOfFaction (титул + фракция) | RimWorld/CharacterCardUtility.cs:264 |
| ChangeModeDesc, DesiredConnectionStrengthDesc, GauranlenModeChangeDescFull, LetterTextPawnConnected, RitualTargetConnectionTornGauranlenTree | TREE_definite | Thing.Label дерева Гауранлен | RimWorld/CompTreeConnection.cs:470 и др. |
| LetterLabelPawnConnected | TREE_label | Thing.Label дерева | RimWorld/RitualOutcomeEffectWorker_ConnectToTree.cs:45 |

## Подробно: DefInjected

| DefType.поле | Аргумент | Источник | Место вызова |
|---|---|---|---|
| SitePartDef.approachOrderString / approachingReportString | {0} | Site.Label: customLabel (DistressCall — с Faction.Name) или SitePartDef.label | RimWorld.Planet/Site.cs:140,142 |
| ThingDef ingestible.ingestCommandString | {0} | Thing.LabelShort | RimWorld/FloatMenuOptionProvider_Ingest.cs:24 |
| ThingDef ingestible.ingestReportString(Eat) | {0} | Thing.LabelShort | RimWorld/JobDriver_Ingest.cs:72,76 |
| ThingDef CompUsable.useLabel | {0_label} | Thing.Label (с xN) | RimWorld/CompUsable.cs:69 |
| ThingDef CompHackable.autohackWarningString | {0} | Thing.Label | RimWorld/CompHackable.cs:516 |
| HediffDef.labelNounPretty | {1} | BodyPartRecord.Label (BodyDef customLabel / BodyPartDef.label) | Verse/HediffDef.cs:325 |
| FactionDef.messageDefendersAttacking | {2} | FactionDef.pawnsPlural фракции игрока | RimWorld/LordJob_DefendBase.cs:64; RimWorld/LordJob_SitePawns.cs:45 |
| JobDef.reportString | {TargetA}/{TargetB} | Thing.Label (с xN); Pawn; Corpse (Keyed DeadLabel); Keyed AreaLower / UnknownLower | Verse.AI/JobDriver.cs:225-242; Verse.AI/JobUtility.cs:53-85 |
| JobDef HaulToPortal/HaulToTransporter.reportString | {TargetA} | не используется | Verse.AI/JobDriver_HaulToContainer.cs:52-60 |
| IncidentDef HerdMigration.letterText | {0} | PawnKindDef.labelPlural / Pluralize(label) | RimWorld/IncidentWorker_HerdMigration.cs:49 |
| IncidentDef MeteoriteImpact.letterText | {0} | ThingDef.label | RimWorld/IncidentWorker_MeteoriteImpact.cs:52 |
| IncidentDef CaravanDemand.letterText | {1} | не используется | RimWorld/IncidentWorker_CaravanDemand.cs:226 |
| IncidentDef Disease_OrganDecay.letterText | {2} | BodyPartRecord.Label | RimWorld/IncidentWorker_Disease.cs:107,111 |
| MentalStateDef TargetedTantrum.beginLetter | {1} | Thing.Label | Verse.AI/MentalState_TargetedTantrum.cs:56 |
| GeneTemplateDef label/description | {0} | SkillDef.label (Aptitude*) / ChemicalDef.label | RimWorld/GeneDefGenerator.cs:65,137,139 |
| ThoughtDef TendedByMedicalSpecialist stage label | {0} | Pawn.LabelShort врача | RimWorld/Thought_Memory.cs:73 |
| ThoughtDef WearingDesiredApparel_* | {APPAREL} | ThingDef.label или Keyed WearingDesiredApparelMulti | RimWorld/Thought_Situational_WearingDesiredApparel.cs:10,12 |
| PreceptDef ApparelDesired_*.description | {APPAREL} | ThingDef.label | RimWorld/Precept_Apparel.cs:155 |
| PreceptDef ApparelDesired_*.description | {GENDER} (Plural) | Keyed Male / Female / All | RimWorld/Precept_Apparel.cs:154; Verse/GenderUtility.cs:20 |
| TileMutatorDef PlantGrove.description | {0} (Plural) | ThingDef.label растения | RimWorld/TileMutatorWorker_PlantGrove.cs:30 |
| GameConditionDef PsychicSuppression description/letterText | {0} (Plural) | Keyed Male / Female | RimWorld/GameCondition_PsychicSuppression.cs:11,13 |
| `[asker_faction_royalFavorLabel]`, `[faction_royalFavorLabel]` | правило | FactionDef.royalFavorLabel | RimWorld.QuestGen/QuestGenUtility.cs:235-247; Verse.Grammar/GrammarUtility.cs:233 |
| `[asker_faction_pawnsPlural]`, `[enemyFaction_pawnsPlural]` | правило | FactionDef.pawnsPlural | Verse.Grammar/GrammarUtility.cs:229 |
| `[asker_faction_leaderTitle]`, `[enemyFaction_leaderTitle]` | правило | титул лидера идеологии (LeaderTitleMaker_*) или FactionDef.leaderTitle/leaderTitleFemale; PreceptDef IdeoRole_Leader.label | Verse.Grammar/GrammarUtility.cs:232; RimWorld/Faction.cs:142-160 |
| `[factionPawnsPlural]` | правило | правило квеста → `[civilOutlander_pawnsPlural]` (FactionDef.pawnsPlural) или литерал | .Data/Ideology/Defs/QuestScriptDefs/Script_EndGame_ArchonexusVictory.xml:59-60 |
| `[lodgersPawnKind_label]` / `_labelPlural` | правило | PawnKindDef.label / labelPlural | Verse.Grammar/GrammarUtility.cs:162,165 |
| `[newTitle]` | правило | RoyalTitleDef.label/labelFemale | RimWorld.QuestGen/QuestNode_Root_BestowingCeremony.cs:188,193 |
| `[targetMineable_label]` | правило | ThingDef.label | RimWorld/CompLongRangeMineralScanner.cs:39-40 |
| `[altarRoomLabel]` | правило | Ideo.WorshipRoomLabel: overriddenWorshipRoomLabel / MemeDef.worshipRoomLabel / RoomRoleDef WorshipRoom.label | RimWorld/IdeoDescriptionUtility.cs:116-119; RimWorld/Ideo.cs:394-407 |
| `[animal]`, `[tool]` (InteractionDef Lesson*) | правило | литералы в самом переводе | Biotech/DefInjected/InteractionDef/Interactions_Social.xml |
| `[subject_primary]` / `[subject_secondary]` (SkillDef_subject) | правило | SkillDef.generalRules / ResearchProjectDef.generalRules / QuestScriptDef.questSubjectRules (`subject`) | Verse/Book.cs:240-336 |
