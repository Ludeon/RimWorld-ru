Я проследил по `.Decompiled` все 105 уникальных аргументов `lookup` из XML. Ниже сводка: что игра подставляет в аргументы таблиц **Case** и **Plural**.

## Типы дефов (поля)

**Предметы и постройки**
- `ThingDef.label`. Это основной источник: предметы, постройки, растения, ресурсы, лекарства, шаттл и т.п. Сюда же относится `ThingDef.label` расы для `ANIMALDEF`, трупа и мяса.
- Поля компонентов внутри `ThingDef.comps`, которые не являются самим дефом:
  - `chargeNoun` из `CompProperties_ApparelReloadable` и `CompProperties_EquippableAbilityReloadable`;
  - `label` циклов биоскульптора (`CompProperties_BiosculpterPod_*Cycle`, аргумент `CYCLE`);
  - `fuelFilter.customSummary` из `CompProperties_Refuelable` (аргумент `FUEL`).
- `ThingStyleDef.overrideLabel` и `stuffProps.stuffAdjective` попадают в составную метку `Thing.Label`.
- `ThingCategoryDef.label` (через `FUEL`).
- `TerrainDef.label`.
- `OrderedTakeGroupDef.label` (через `{1_plural}`).

**Пешки**
- `PawnKindDef.label`, `labelMale`, `labelFemale`, `labelPlural`.
- `PawnKindDef.lifeStages[].label`, `labelMale`, `labelFemale`. Это метка безымянных животных.
- `XenotypeDef.label` и `MutantDef.label` (в `PawnCount`).
- `ScenarioDef.xenotypeCounts[].description` и `mutantCounts[].description`.

**Здоровье**
- `HediffDef.label`, включая `stages[].overrideLabel`.
- `BodyPartDef.label` и `BodyDef.customLabel`. Это `{1}` в `labelNounPretty` и часть тела в `Disease_OrganDecay`.
- `ChemicalDef.label`.
- `PawnCapacityDef.label`.
- `MentalStateDef.label`.
- `DamageDef.label`.
- `GeneDef.label`.

**Фракции и Royalty**
- `FactionDef.pawnsPlural`, `pawnSingular`, `royalFavorLabel`, `leaderTitle` и `leaderTitleFemale`.
- `RoyalTitleDef.label` и `labelFemale`. Чаще всего игра берёт форму по полу через `GetLabelFor`, но в `BestowingCeremony…` и `LetterRoyalTitleCantBeInherited` всегда идёт только `label`.
- `AbilityDef.label` и `VerbProperties.label` (в `UsingVerb`).

**Мир и карта**
- `SitePartDef.label`.
- `WorldObjectDef.label`.
- `PlanetLayerDef.label`.
- `MapGeneratorDef.label`.
- `RoomRoleDef.label`.
- `GameConditionDef.label`.

**Навыки и Ideology**
- `SkillDef.label` и `SkillDef.skillLabel`.
- `MemeDef.label` и `MemeDef.worshipRoomLabel`.
- `PreceptDef.label` (`IdeoRole_Leader`).
- `IssueDef.label`.
- `StyleCategoryDef.label`.

## Keyed-строки, которые приходят в аргумент

- **Люди и пол:** `Male`, `Female`, `All`, `Animal`, `Colonist`, `Slave`, `None`, `People`.
- **Даты:**
  - `QuadrumAprimay`, `QuadrumJugust`, `QuadrumSeptober`, `QuadrumDecembary` и их варианты `_Short`;
  - `SeasonSpring`, `SeasonSummer`, `SeasonFall`, `SeasonWinter`, `SeasonPermanentSummer`, `SeasonPermanentWinter`.
- **Множители:** `FleshConsumption`, `FertilityLower`, `TemperatureLower`, `LightLower` (в `StatsReport_MultiplierFor`).
- **Цели и места:** `DeadLabel` (метка трупа), `AreaLower`, `UnknownLower`, `Location`, `AnElectricalConduit`.
- **Списки при выборе вещей для новой колонии:** `AnimalsLower`, `RelicLower`, `RelicsLower`, `ItemsLower`.
- **Причины в `CannotUseReason` / `CannotSaveXenogermTemplate` / `FUEL`:** `IncapableOfCapacity`, `NoCommsTarget`, `CryptosleepCasketGuestsNotAllowed`, `NoGenepacksAvailable`, `NoPath`, `GenepackPlural`, `XenotypeName`, `UsableIngredients`.
- **Составные строки** (ключ плюс подставленное значение, целиком в таблицу не попадут):
  - `ThingMadeOfStuffLabel`, `QualityCategory_*`;
  - `PreciousLumpLabel`, `CaravanLeaderCaravanName`;
  - `SomeonesRoom`, `CouplesRoom`;
  - `TitleOfFaction`, `NamedXenogerm`, `WearingDesiredApparelMulti`, `AND`.

## Значения не из дефов (в Case.txt их не внести)

- Имена пешек.
- Названия поселений и караванов, `Faction.Name`.
- То, что генерирует идеология: названия прецептов, название храма, титул лидера.
- Метки генпаков.
- `Thing.Label` с суффиксами ` xN` и `(качество)`. Это касается `{X_label}`, `{TargetA}`/`{TargetB}` в `JobDef.reportString`, `CompUsable.useLabel` и `{1}` в `TargetedTantrum`.

## Ошибки и мёртвые ключи

- **`CaptureLower`** ([Core/Keyed/FloatMenu.xml:221](Core/Keyed/FloatMenu.xml#L221)) использует `{1_labelShort}`, но код передаёт только `{0}` (`FloatMenuOptionProvider_CaptureEntity.cs:32`). Я проверил это сам. Нужно заменить на `{0_labelShort}`.
- **Ключи без вызова в коде:** `Arrest`, `GeneratesResourcesEvery`, `GoodwillChangedReason_UsedAbility`, `GoodwillChangedReason_UsedItem`, `GoodwillChangedReason_UsedForbiddenThing`, `LetterFoundPreciousLump`, `MechAssemblyCompleteIn`, `MonumentOverlapsBuilding`, `MessageInsectTameDesignated`, `CannotDisconnectMech`, `EnterSubcoreScanner`, `CannotPickUpSome`, `MessageDefendersAttacking`.
- **Скорее всего не показываются игре:**
  - `LetterLawViolationDetectedForbiddenThingUse`: его вызывает только код, до которого не доходит ни один вызов.
  - `IncidentDef CaravanDemand.letterText`: поле устарело, игра берёт текст из keyed `CaravanDemand`.
  - `reportString` у `HaulToPortal` и `HaulToTransporter`: игра выводит keyed `ReportHaulingTo`.
- **`[animal]` и `[tool]`** в `InteractionDef` определены только в самом переводе ([Biotech/DefInjected/InteractionDef/Interactions_Social.xml](Biotech/DefInjected/InteractionDef/Interactions_Social.xml)). Их значения — литералы из того же файла.

Подробная таблица «ключ → аргумент → источник → место вызова в коде» тоже есть. Могу сохранить её в файл или сразу дополнить по этому списку `ENTITY_PATTERNS` в [check_wordinfo.py](tools/check_wordinfo.py).