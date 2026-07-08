# android-excellence Plugin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `android-excellence` Claude Code plugin — 8 skills (5 knowledge + 3 workflow) + 1 `android-reviewer` subagent — distilling Now in Android (NIA) best practices, per the approved spec at `docs/superpowers/specs/2026-07-08-android-excellence-plugin-design.md`.

**Architecture:** A standard Claude Code plugin repo: `.claude-plugin/` manifest, `skills/<name>/SKILL.md` (+ `references/`), `agents/android-reviewer.md`. Knowledge skills use progressive disclosure (short SKILL.md, detail in references). The review checklist lives in exactly one file consumed by both the review skill and the agent via `${CLAUDE_PLUGIN_ROOT}`.

**Tech Stack:** Markdown + YAML frontmatter, JSON manifests, bash validation. Content is distilled from the NIA checkout at `~/Documents/GitHub/nowinandroid` (read-only source; **never** referenced by path inside plugin content).

## Global Constraints

- All skill/agent content in **English**; `README.md` in **Vietnamese**.
- Every SKILL.md frontmatter has exactly `name` and `description`; description starts with `Use when`.
- SKILL.md target ≤ ~150 lines; deep detail goes in `references/*.md`.
- References are **self-contained**: copy (shortened) code excerpts from NIA into the file. Forbidden: any path under `~/Documents/GitHub/nowinandroid` appearing in plugin content.
- Every mention of graphify must be conditional: "If `graph.json` or `graphify-out/` exists in the project, prefer `graphify query/explain/path`; otherwise use Grep/Glob."
- Checklist single source of truth: `skills/android-review/references/checklist.md`, referenced elsewhere only as `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md`.
- Principles first: every rule states *why* in one clause; NIA-stack examples (Hilt/Room/Retrofit) are illustrations, with a one-line note when the principle transfers to other libs (Koin/Ktor…).
- Plugin name `android-excellence`, version `0.1.0`. Repo: `~/Documents/GitHub/android-excellence` (already a git repo with the spec committed).
- Commit at the end of every task. Run all commands from repo root `~/Documents/GitHub/android-excellence`.

**Reusable validation snippet** (referenced by several tasks as "frontmatter check"):

```bash
f=skills/<SKILL>/SKILL.md
head -1 "$f" | grep -qx -- '---' && grep -q '^name: ' "$f" && grep -q '^description: Use when' "$f" && echo OK || echo FAIL
wc -l "$f"   # expect <= ~150
```

---

### Task 1: Plugin scaffold (manifests)

**Files:**
- Create: `.claude-plugin/plugin.json`
- Create: `.claude-plugin/marketplace.json`

**Interfaces:**
- Produces: installable plugin identity `android-excellence` that Tasks 2–11 add content into; marketplace source `./` for local install (Task 12 uses it).

- [ ] **Step 1: Write `.claude-plugin/plugin.json`**

```json
{
  "name": "android-excellence",
  "version": "0.1.0",
  "description": "Android development best practices distilled from Now in Android: architecture, modularization, Compose, testing, Kotlin conventions — plus feature scaffolding, project bootstrap, and code review workflows.",
  "author": { "name": "Ben", "email": "dquang0706@gmail.com" }
}
```

- [ ] **Step 2: Write `.claude-plugin/marketplace.json`**

```json
{
  "name": "android-excellence",
  "owner": { "name": "Ben", "email": "dquang0706@gmail.com" },
  "plugins": [
    {
      "name": "android-excellence",
      "source": "./",
      "description": "Android best practices from Now in Android: 5 knowledge skills, 3 workflow skills, 1 review agent."
    }
  ]
}
```

- [ ] **Step 3: Validate JSON**

Run: `python3 -m json.tool .claude-plugin/plugin.json && python3 -m json.tool .claude-plugin/marketplace.json`
Expected: both print formatted JSON, exit 0.

- [ ] **Step 4: Commit**

```bash
git add .claude-plugin && git commit -m "feat: plugin manifests for android-excellence"
```

---

### Task 2: `android-architecture` knowledge skill

**Files:**
- Create: `skills/android-architecture/SKILL.md`
- Create: `skills/android-architecture/references/ui-layer.md`
- Create: `skills/android-architecture/references/data-layer.md`
- Create: `skills/android-architecture/references/domain-layer.md`

**Interfaces:**
- Produces: rule statements that Task 7's checklist cites under "Architecture" (rule IDs `ARCH-1..n` — number every rule heading in references, e.g. `### ARCH-3: One StateFlow per screen`).

**NIA sources to distill (read these, extract shortened excerpts):**
- `feature/foryou/impl/src/main/kotlin/com/google/samples/apps/nowinandroid/feature/foryou/impl/ForYouViewModel.kt` — `stateIn(WhileSubscribed(5_000))`, combining flows into UiState, `SavedStateHandle` nav args.
- `feature/foryou/impl/src/main/kotlin/com/google/samples/apps/nowinandroid/feature/foryou/impl/OnboardingUiState.kt` — sealed interface UiState shape.
- `core/data/src/main/kotlin/com/google/samples/apps/nowinandroid/core/data/repository/OfflineFirstNewsRepository.kt` and `core/data/src/main/kotlin/com/google/samples/apps/nowinandroid/core/data/SyncUtilities.kt` — offline-first repo + `Synchronizer`/`changeListSync`.
- `sync/work/src/main/kotlin/com/google/samples/apps/nowinandroid/sync/workers/SyncWorker.kt` — WorkManager sync entry.
- `core/domain/src/main/kotlin/com/google/samples/apps/nowinandroid/core/domain/GetFollowableTopicsUseCase.kt` — use case with `operator fun invoke`.

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter (verbatim):

```yaml
---
name: android-architecture
description: Use when writing or modifying Android ViewModels, repositories, use cases, data sources, or screen state — enforces official Android architecture, three layers, unidirectional data flow, Kotlin Flow streams, and offline-first data.
---
```

Body sections (write fully, ≤150 lines total):
1. **Core principles** — bullets: three layers (UI / optional domain / data), official guidance NOT Clean Architecture ("nothing too experimental"); UDF: events flow down, data flows up, all reads are cold Flow streams from the data layer; offline-first by default: local database is the source of truth, network only syncs; domain layer is optional — add a use case only when logic combines multiple repositories or is reused by ≥2 ViewModels.
2. **Red flags table** (verbatim):

| Thought | Reality |
|---|---|
| "I'll fetch from network and show it directly" | Local store is the source of truth; network syncs the store, UI reads the store. |
| "This screen needs a quick mutable var in the ViewModel" | Expose one `StateFlow<UiState>`; mutation goes through events, not shared vars. |
| "Every repository call needs a UseCase" | Domain layer is optional — a pass-through use case is over-engineering. |
| "I'll catch exceptions in the ViewModel with try/catch" | Errors travel inside the stream (`Result`/`catch`), not around it. |
| "Compose state can live in the composable for this data" | Business/screen state lives in the ViewModel; composables hold only UI-local state. |

3. **Reference map** — table: `references/ui-layer.md` (ViewModel/UiState/stateIn), `references/data-layer.md` (repos, offline-first, sync, DataStore), `references/domain-layer.md` (use cases: when yes/no).

- [ ] **Step 2: Write `references/ui-layer.md`**

Numbered rules `ARCH-1..ARCH-6`, each: rule → why → NIA excerpt (shortened, ≤25 lines each) → transfer note. Cover: (1) sealed-interface UiState per screen (excerpt from `OnboardingUiState.kt`); (2) single exposed `StateFlow<UiState>` built with `stateIn(viewModelScope, WhileSubscribed(5_000), Loading)` — include why 5s (survives config change, stops on background) (excerpt from `ForYouViewModel.kt`); (3) no Android framework classes in ViewModels except `SavedStateHandle`; (4) nav args via `SavedStateHandle`; (5) events as ViewModel functions, not exposed mutable state; (6) `collectAsStateWithLifecycle` on the Compose side.

- [ ] **Step 3: Write `references/data-layer.md`**

Rules `ARCH-7..ARCH-12`: repository interface in `data`, exposed as streams; offline-first impl naming `OfflineFirst*`; Room = source of truth; `Synchronizer`/`changeListSync` pattern + WorkManager (`SyncWorker`) for background sync; Proto DataStore for preferences; errors into the stream via `catch`/`Result`. Excerpts from `OfflineFirstNewsRepository.kt` (interface + `syncWith` override, shortened) and `SyncUtilities.kt` (`suspendRunCatching` idea).

- [ ] **Step 4: Write `references/domain-layer.md`**

Rules `ARCH-13..ARCH-15`: use case = stateless Kotlin class with `operator fun invoke(...): Flow<T>` (excerpt `GetFollowableTopicsUseCase.kt`); create one only when combining repos / reused logic; never for pass-through calls (anti-example inline: `class GetUserUseCase(repo) { operator fun invoke() = repo.user }` → just inject the repo).

- [ ] **Step 5: Validate + commit**

Run frontmatter check with `<SKILL>=android-architecture`; also `grep -rn "nowinandroid\b" skills/android-architecture/ | grep -v "Now in Android" || true` → expect no local-path references (package names `com.google.samples.apps.nowinandroid` inside code excerpts are acceptable; paths like `/Users/` or `~/Documents` are FAIL — check: `grep -rn '~/Documents\|/Users/' skills/android-architecture/` → empty).

```bash
git add skills/android-architecture && git commit -m "feat: android-architecture knowledge skill"
```

---

### Task 3: `android-modularization` knowledge skill

**Files:**
- Create: `skills/android-modularization/SKILL.md`
- Create: `skills/android-modularization/references/module-catalog.md`
- Create: `skills/android-modularization/references/convention-plugins.md`

**Interfaces:**
- Produces: rules `MOD-1..n` (numbered as in Task 2) cited by Task 7 checklist; module-type table consumed conceptually by Task 9 (`new-feature`) and Task 10 (`new-project`).

**NIA sources:** `docs/ModularizationLearningJourney.md`; `feature/foryou/api/` + `feature/foryou/impl/` (build.gradle.kts of each); `build-logic/convention/src/main/kotlin/` (AndroidFeatureApiConventionPlugin.kt, AndroidFeatureImplConventionPlugin.kt, AndroidLibraryConventionPlugin.kt, HiltConventionPlugin.kt); `gradle/libs.versions.toml` (structure only); `core/navigation/src/main/kotlin/.../Navigator.kt`; `feature/foryou/api/src/main/kotlin/.../navigation/ForYouNavKey.kt`.

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: android-modularization
description: Use when creating Gradle modules, adding dependencies between modules, or editing build.gradle.kts, settings.gradle.kts, or version catalogs in an Android project — enforces module dependency rules and convention plugins.
---
```

Body: **The dependency rules table** (verbatim — this is the heart of the skill):

| From | May depend on | Never |
|---|---|---|
| `app` | any `feature:*:api`/`impl`, any `core` | — |
| `feature:X:impl` | `feature:Y:api`, needed `core` | any other `feature:*:impl` |
| `feature:X:api` | minimal `core` (navigation types) | any other feature |
| `core:*` | other `core` modules | `feature:*`, `app` |

Plus principles: class used by one feature stays in that feature; shared → move to the fitting `core` module; `api` holds only navigation keys (excerpt `ForYouNavKey.kt`); build config duplication goes into convention plugins, not copy-paste. Red flags table: "just this once import another feature's impl" / "I'll put the shared model in the feature that made it first" / "copy the android block to the new module". Reference map table.

- [ ] **Step 2: Write `references/module-catalog.md`**

Table of NIA core modules and responsibilities (from ModularizationLearningJourney.md + `ls core/`): `model` (pure JVM/Kotlin, zero Android), `common` (Result, dispatchers, DI qualifiers), `network`, `database`, `datastore`(+`-proto`,`-test`), `data`(+`-test`), `domain`, `designsystem`, `ui`, `navigation`, `analytics`, `notifications`, `testing`, `screenshot-testing`. One line each: what belongs there, what does not. Then the feature `api`/`impl` split with the Navigator pattern excerpt (`Navigator.navigate(NavKey)` — features navigate via other features' api keys).

- [ ] **Step 3: Write `references/convention-plugins.md`**

Explain included build `build-logic` (why: single place for build config, typed Kotlin, no `subprojects {}` magic). Shortened excerpt of ONE full convention plugin (`AndroidLibraryConventionPlugin.kt`) + registration in `build-logic/convention/build.gradle.kts` (`gradlePlugin { plugins { register(...) } }` block) + usage in a module (`plugins { alias(libs.plugins.nowinandroid.android.library) }` → rename note: use your own namespace). List the NIA plugin set as a menu: application, application-compose, library, library-compose, feature-api, feature-impl, hilt, room, jacoco, lint. Version catalog: structure of `[versions]/[libraries]/[plugins]` with 5-line excerpt.

- [ ] **Step 4: Validate + commit**

Frontmatter check (`<SKILL>=android-modularization`); path-leak check as Task 2 Step 5.

```bash
git add skills/android-modularization && git commit -m "feat: android-modularization knowledge skill"
```

---

### Task 4: `android-compose` knowledge skill

**Files:**
- Create: `skills/android-compose/SKILL.md`
- Create: `skills/android-compose/references/design-system.md`
- Create: `skills/android-compose/references/patterns.md`

**Interfaces:**
- Produces: rules `UI-1..n` cited by Task 7 checklist.

**NIA sources:** `core/designsystem/src/main/kotlin/.../component/Button.kt` (NiaButton API shape), `.../theme/Theme.kt` (NiaTheme), `feature/foryou/impl/src/main/kotlin/.../ForYouScreen.kt` (route-level vs screen-level split, previews), `app-nia-catalog/` (existence only, 3-line description), `core/ui/` (a composite component using models, e.g. news feed item).

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: android-compose
description: Use when writing or modifying Jetpack Compose UI — screens, components, theming, previews — enforces stateless composables, state hoisting, design-system components, and Material 3 patterns.
---
```

Body principles: two-layer screens — route-level composable takes ViewModel + `collectAsStateWithLifecycle`, screen-level takes plain state + lambdas (testable, previewable); never pass ViewModel deeper than route level; `modifier: Modifier = Modifier` is the first optional parameter of every public composable; use design-system components (`NiaButton`) and theme tokens (`MaterialTheme.colorScheme.*`) — never hardcoded colors/sizes; every screen-level composable and DS component has `@Preview`. Red flags: "pass the ViewModel down, it's easier" / "just use Color(0xFF...) here" / "preview later". Reference map.

- [ ] **Step 2: Write `references/design-system.md`**

The two-module rule: `core/designsystem` = pure components, wraps Material 3, NO domain models; `core/ui` = composite components that combine DS + `core/model` types. Shortened `NiaButton` excerpt showing API conventions (content slots, modifier param, enabled). `NiaTheme` excerpt: colorScheme selection (dark/dynamic), typography; rule: consume via `MaterialTheme.*` tokens. Catalog app pattern (3 lines: a mini app listing DS components for visual check). Transfer note: same split applies with any DS naming.

- [ ] **Step 3: Write `references/patterns.md`**

Rules with mini-excerpts: `LazyColumn`/`LazyVerticalGrid` items MUST have stable `key` (+ `contentType` where lists mix types); `remember`/`derivedStateOf` for computed UI values; `collectAsStateWithLifecycle` (never `collectAsState` in app code); adaptive layouts via `WindowSizeClass` (route decides list-detail vs single pane — NiaApp excerpt reference); edge-to-edge: insets via `Modifier.safeDrawingPadding()` family — one paragraph, then: "For full edge-to-edge migration work, use the dedicated `edge-to-edge` skill if installed — do not improvise."

- [ ] **Step 4: Validate + commit**

Frontmatter + path-leak checks.

```bash
git add skills/android-compose && git commit -m "feat: android-compose knowledge skill"
```

---

### Task 5: `android-testing` knowledge skill

**Files:**
- Create: `skills/android-testing/SKILL.md`
- Create: `skills/android-testing/references/local-tests.md`
- Create: `skills/android-testing/references/ui-tests.md`

**Interfaces:**
- Produces: rules `TEST-1..n` cited by Task 7 checklist.

**NIA sources:** `core/testing/src/main/kotlin/.../repository/TestUserDataRepository.kt` (fake with `MutableStateFlow`/emit helpers), `core/testing/src/main/kotlin/.../util/MainDispatcherRule.kt`, `feature/foryou/impl/src/test/kotlin/.../ForYouViewModelTest.kt` (arrange fakes → collect → assert with Turbine/Truth), `feature/foryou/impl/src/test/kotlin/.../ForYouScreenScreenshotTests.kt`, `core/data-test/src/main/kotlin/.../repository/FakeUserDataRepository.kt` (demo-flavor fake — note the two kinds of test doubles), `core/screenshot-testing/src/main/kotlin/.../util/ScreenshotHelper.kt` (existence + purpose).

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: android-testing
description: Use when writing tests for Android or Kotlin code, choosing a test strategy, or setting up test infrastructure — enforces test doubles (fakes) instead of mocking frameworks, Turbine for Flow assertions, and screenshot tests.
---
```

Body: philosophy — NO mocking frameworks (no Mockito/MockK): write fakes implementing the real interface, backed by `MutableStateFlow`/in-memory lists, shared in a `testing`/`*-test` module so all modules reuse them; test behavior through public API, never implementation details; ViewModel tests: real ViewModel + fake repos + `MainDispatcherRule`. Scope line: "This skill governs *how* to test; superpowers:test-driven-development governs *when* to write them." Red flags: "quickly mock this interface" / "verify(repo).getUser() was called" (interaction testing = implementation detail) / "screenshot tests can't run locally so skip tests". Reference map.

- [ ] **Step 2: Write `references/local-tests.md`**

Excerpts: `TestUserDataRepository` (shortened — backing `MutableSharedFlow`/`StateFlow` + `sendUserData()` helper); `MainDispatcherRule` (full, it's ~20 lines); ViewModel test skeleton from `ForYouViewModelTest.kt` (one test shortened: given fakes → `viewModel.uiState` assert via Turbine `awaitItem()` or `first()`, Truth `assertThat`). State the stack: kotlinx-coroutines-test, Turbine (complex Flow sequences), Truth (assertions). Transfer note: same fakes philosophy with kotest/JUnit5.

- [ ] **Step 3: Write `references/ui-tests.md`**

Feature UI tests: `ComposeTestRule` with `ComponentActivity` (not MainActivity) — big flows only in `:app`. Screenshot tests: Roborazzi + Robolectric, run `./gradlew verifyRoborazziDemoDebug`; **never commit screenshots generated on a workstation — CI generates them** (from NIA AGENTS.md rule). Hilt instrumented testing: custom `HiltTestRunner`, replace data modules with the `data-test` doubles. Gradle-managed devices one-liner. Shortened excerpt of one screenshot test from `ForYouScreenScreenshotTests.kt`.

- [ ] **Step 4: Validate + commit**

Frontmatter + path-leak checks.

```bash
git add skills/android-testing && git commit -m "feat: android-testing knowledge skill"
```

---

### Task 6: `kotlin-conventions` knowledge skill

**Files:**
- Create: `skills/kotlin-conventions/SKILL.md`
- Create: `skills/kotlin-conventions/references/coroutines-flow.md`
- Create: `skills/kotlin-conventions/references/di-conventions.md`
- Create: `skills/kotlin-conventions/references/naming-idioms.md`

**Interfaces:**
- Produces: rules `KT-1..n` cited by Task 7 checklist.

**NIA sources:** `core/common/src/main/kotlin/com/google/samples/apps/nowinandroid/core/common/network/NiaDispatchers.kt` (qualifier: `annotation class Dispatcher(val niaDispatcher: NiaDispatchers)`), `.../network/di/DispatchersModule.kt`, `.../network/di/CoroutineScopesModule.kt` (`@ApplicationScope`), `.../result/Result.kt` (sealed interface `Result<out T>` — `Success(data)`, `Error(exception)` — plus `Flow<T>.asResult()`; copy the variants exactly as in source), `core/data/src/main/kotlin/.../di/DataModule.kt` (`@Binds` bindings).

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: kotlin-conventions
description: Use when writing any Kotlin code in an Android project, including pure JVM modules — cross-cutting rules for coroutines and Flow, dispatcher injection, Result-based error handling, naming, dependency injection, and immutability.
---
```

Body — five rule groups (short, detail in references): **Coroutines/Flow** — never hardcode `Dispatchers.IO`: inject via qualifier; never `GlobalScope`: inject `@ApplicationScope`; `flowOn` belongs in the data layer; cold flows from repos, `stateIn` only in state holders. **Errors** — sealed `Result<T>` + `Flow.asResult()`: exceptions ride inside the stream. **Naming** — interface = clean noun (`NewsRepository`); impl prefix = strategy: `OfflineFirst*`, `Default*`, `Retrofit*`, `Demo*`, `Fake*`, `Test*`. **DI** — constructor injection only; `@Binds` interface→impl; qualifier annotations, never string names. **Idioms** — `val` and immutable collections by default; sealed interfaces model state; `!!` is forbidden; models are `data class` in a pure JVM module. Red flags table: "Dispatchers.IO is fine inline here" / "GlobalScope.launch for fire-and-forget" / "NewsRepositoryImpl is a fine name" (name the strategy instead) / "!! because I know it's not null". Reference map.

- [ ] **Step 2: Write the three reference files**

- `references/coroutines-flow.md`: full `NiaDispatchers.kt` excerpt (it is ~10 lines) + `DispatchersModule.kt` provides + `@ApplicationScope` from `CoroutineScopesModule.kt`; testability why (swap dispatcher in tests — links to `MainDispatcherRule` idea); `flowOn`/cold-hot rules with 5-line examples. Transfer note for Koin (qualifier equivalents).
- `references/di-conventions.md`: `@Binds` excerpt from `DataModule.kt` (2 bindings, shortened); constructor injection example; qualifier-vs-named rationale.
- `references/naming-idioms.md`: naming table (interface → impl variants with the real NIA class names as rows); idioms with wrong→right pairs (var+mutableList → val+list; nullable chain + `!!` → `?:`/`checkNotNull` with message; enum/flags → sealed interface).

- [ ] **Step 3: Validate + commit**

Frontmatter + path-leak checks.

```bash
git add skills/kotlin-conventions && git commit -m "feat: kotlin-conventions knowledge skill"
```

---

### Task 7: `android-review` workflow skill + checklist (single source of truth)

**Files:**
- Create: `skills/android-review/references/checklist.md`
- Create: `skills/android-review/SKILL.md`

**Interfaces:**
- Consumes: rule IDs from Tasks 2–6 (`ARCH-*`, `MOD-*`, `UI-*`, `TEST-*`, `KT-*`).
- Produces: `checklist.md` — the ONLY checklist file; Task 8's agent reads it at `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md`. Severity vocabulary `Blocker / Should fix / Nit` used verbatim by Task 8.

- [ ] **Step 1: Write `references/checklist.md`**

Structure: intro line ("Every finding MUST cite one rule ID below + file:line"), then sections mirroring the five skills. Each entry: `- [SEVERITY-default] RULE-ID — one-line check`. Content (write all of these, expanding each to a checkable one-liner; default severities as given):

- **Module boundaries [Blocker]:** feature:impl imports another feature's impl; core imports feature/app; api module contains more than navigation keys; shared class left inside one feature.
- **Architecture [Blocker unless noted]:** ViewModel exposes mutable state (`MutableStateFlow` public, exposed `var`); network treated as source of truth (UI renders fetch result directly, skipping local store) [Should fix when app is explicitly online-only]; Android framework types in ViewModel beyond SavedStateHandle; try/catch around stream instead of errors-in-stream [Should fix]; pass-through UseCase [Should fix — over-engineering]; interface with single impl and no test/flavor reason [Nit — over-engineering].
- **Compose [Should fix unless noted]:** composable below route level takes a ViewModel [Blocker]; hardcoded color/dimension instead of theme token; `collectAsState` instead of `collectAsStateWithLifecycle`; missing stable `key` in Lazy lists; public composable missing `modifier: Modifier = Modifier` param; missing `@Preview` on new screen-level composable [Nit].
- **Coroutines/Kotlin [Blocker unless noted]:** hardcoded `Dispatchers.*` in ViewModel/repo; `GlobalScope` anywhere; `!!` [Should fix]; `var`/mutable collection where `val`/immutable works [Nit]; impl name without strategy prefix [Nit].
- **Testing [Should fix unless noted]:** new logic (ViewModel/repo/use case) with no test; mocking framework introduced [Blocker — fakes only]; interaction-verify assertions (`verify(x).y()`); screenshot PNGs committed from workstation [Blocker].
- **Severity legend + escalation note:** reviewer may raise/lower severity with one-line justification.

- [ ] **Step 2: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: android-review
description: Use when reviewing Android or Kotlin code changes for best-practice compliance — checks architecture, module boundaries, Compose patterns, testing, and conventions against a Now-in-Android-derived checklist.
---
```

Body (write fully): scope note ("domain-specific review layer; does not replace general review processes — both can run on large PRs"). Procedure:
1. Determine scope: uncommitted diff (`git diff HEAD`) / branch (`git diff main...HEAD`) / PR (`gh pr diff <n>`). Ask only if ambiguous.
2. If diff < ~50 changed lines: review inline — read `references/checklist.md` (path relative to this skill) and apply.
3. Else: dispatch the `android-reviewer` agent (Agent tool), passing: the scope command, and instruction to read `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md`.
4. Relay findings grouped **Blocker / Should fix / Nit**; every finding = rule ID + `file:line` + one-sentence defect + concrete fix. No findings → say so plainly.

- [ ] **Step 3: Validate + commit**

Frontmatter check; `grep -c "Blocker" skills/android-review/references/checklist.md` → ≥5.

```bash
git add skills/android-review && git commit -m "feat: android-review skill with single-source checklist"
```

---

### Task 8: `android-reviewer` subagent

**Files:**
- Create: `agents/android-reviewer.md`

**Interfaces:**
- Consumes: `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md` (Task 7); severity vocabulary Blocker/Should fix/Nit.
- Produces: agent name `android-reviewer` that Task 7's SKILL.md dispatches.

- [ ] **Step 1: Write `agents/android-reviewer.md`**

Frontmatter (verbatim):

```yaml
---
name: android-reviewer
description: Use when reviewing Android/Kotlin code changes for best-practice compliance — architecture, module boundaries, Compose, testing, conventions. Reviews a diff independently with clean context and reports rule-based findings.
tools: Read, Grep, Glob, Bash
model: inherit
---
```

Body — write fully, procedure:
1. Read the checklist at `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md`. It is the ONLY rule source — do not invent rules.
2. Obtain the diff per the scope given in your task prompt (`git diff`/`gh pr diff`).
3. For every hunk: Read the surrounding file (not just the hunk). Structural questions (who calls this, cross-module deps): if `graph.json` or `graphify-out/` exists, `graphify explain "<Class>"` / `graphify path "A" "B"`; otherwise Grep. Graph output is a lead, never evidence — confirm in source.
4. Findings: each must map to one rule ID, carry `file:line`, severity (checklist default unless justified), a one-sentence defect statement, and a concrete fix. Verify each finding by re-reading code before reporting. Drop anything you cannot confirm.
5. Do NOT propose refactors outside the diff scope. Do NOT edit files.
6. Output format: `## Blockers` / `## Should fix` / `## Nits` sections, or "No findings — checked N files against M rules."

- [ ] **Step 2: Validate + commit**

Run: `grep -q 'skills/android-review/references/checklist.md' agents/android-reviewer.md && echo OK` → OK (path consistency with Task 7).

```bash
git add agents && git commit -m "feat: android-reviewer subagent"
```

---

### Task 9: `new-feature` workflow skill

**Files:**
- Create: `skills/new-feature/SKILL.md`

**Interfaces:**
- Consumes: module rules (Task 3), architecture patterns (Task 2), test patterns (Task 5) — referenced by skill name, content not duplicated.

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: new-feature
description: Use when scaffolding a new feature module in an Android project — creates api/impl modules or matches existing structure, ViewModel, screen, navigation wiring, and test skeletons following Now in Android patterns.
---
```

Body — write fully as a checklist procedure:
1. **Gate:** implementation-phase skill. If the feature's requirements/design are not yet agreed with the user, STOP and run `superpowers:brainstorming` first.
2. Ask (one question, options): feature name, screens, data dependencies.
3. **Detect project structure:** if `graph.json`/`graphify-out/` exists → `graphify query "app navigation host"` / `graphify explain` on an existing feature; else Glob `feature/*/`, Grep for `NavHost|NavDisplay|entryProvider`. Decide: api/impl split? convention plugins? version catalog? **Match what exists — never impose NIA layout on a differently-shaped project; apply only the dependency principles** (android-modularization skill).
4. Scaffold (NIA-shaped projects): `feature/<name>/api` — build.gradle.kts (feature-api convention plugin) + `<Name>NavKey`; `feature/<name>/impl` — build.gradle.kts, `<Name>ViewModel` (UiState sealed interface + `stateIn` per android-architecture), `<Name>Screen` (route-level + screen-level split per android-compose), DI module if the project pattern needs one. Non-NIA projects: same artifacts in the project's own package/module layout.
5. Register: `settings.gradle.kts` includes; wire nav key into the app's NavHost/NavDisplay; add to `app` dependencies.
6. Test skeletons (per android-testing): `<Name>ViewModelTest` using existing fakes (create a fake in the project's testing module if missing), screenshot test if the project has Roborazzi.
7. Verify: project's build command for the new modules (e.g. `./gradlew :feature:<name>:impl:assembleDemoDebug` — read the project CLAUDE.md for the real variant) + `spotlessApply` if configured. Report files created + build result.

- [ ] **Step 2: Validate + commit**

Frontmatter check (`<SKILL>=new-feature`).

```bash
git add skills/new-feature && git commit -m "feat: new-feature scaffolding workflow skill"
```

---

### Task 10: `new-project` workflow skill

**Files:**
- Create: `skills/new-project/SKILL.md`
- Create: `skills/new-project/references/gradle-skeleton.md`
- Create: `skills/new-project/references/claude-md-template.md`

**Interfaces:**
- Consumes: convention-plugin patterns (Task 3 reference file — duplicated here in template form on purpose: this file is the copy-paste source, Task 3's is the explanation).
- Produces: `claude-md-template.md` also linked from README (Task 11).

**NIA sources:** `gradle/libs.versions.toml`, `settings.gradle.kts`, `build-logic/settings.gradle.kts`, `build-logic/convention/build.gradle.kts`, `AndroidApplicationConventionPlugin.kt`, `AndroidLibraryConventionPlugin.kt`, `HiltConventionPlugin.kt`, `.../KotlinAndroid.kt`, NIA root `AGENTS.md` (shape of the CLAUDE.md template).

- [ ] **Step 1: Write `SKILL.md`**

Frontmatter:

```yaml
---
name: new-project
description: Use when bootstrapping a new Android project from scratch — creates a minimal Gradle skeleton with convention plugins, version catalog, core and feature module structure, and a project CLAUDE.md.
---
```

Body — procedure: (1) ask package name, minSdk, needs network? needs database? (one question, multi-part); (2) YAGNI: create ONLY `app`, `core/model`, `core/designsystem`, one sample feature; add `core/data` + `core/network`/`core/database` only if answered yes; (3) generate files from `references/gradle-skeleton.md` templates, substituting package/name; (4) generate `CLAUDE.md` from `references/claude-md-template.md`; (5) run `./gradlew assembleDebug` (or the flavor variant if flavors were requested) — must be green before handoff; (6) suggest (do not run): `git init`, graphify install (optional, per-project decision).

- [ ] **Step 2: Write `references/gradle-skeleton.md`**

Complete minimal templates (actual file contents with `{{PACKAGE}}`/`{{APP_NAME}}`/`{{MIN_SDK}}` placeholders — placeholders are the template's contract, filled by the skill at runtime): `settings.gradle.kts` (includes build-logic, repos, modules), `gradle/libs.versions.toml` (versions: AGP, Kotlin, Hilt, Compose BOM, coroutines; libraries; plugins — copy current version numbers from the NIA catalog when writing this file), `build-logic/settings.gradle.kts` + `build-logic/convention/build.gradle.kts` (registering 4 plugins: android-application, android-library, android-feature, hilt), the 4 convention plugin .kt files (shortened from NIA — application, library, feature, hilt) + shared `KotlinAndroid.kt` configure fn, root `build.gradle.kts`, one module `build.gradle.kts` per type (app / core library / feature), minimal `AndroidManifest.xml`, `MainActivity` + theme stub, spotless setup (optional block, from NIA `spotless/`).

- [ ] **Step 3: Write `references/claude-md-template.md`**

Template modeled on NIA's AGENTS.md sections: project one-liner; architecture bullets (layers, DI, navigation — pre-filled with this skeleton's choices); module table; **Commands** (build `./gradlew assembleDebug`, test `./gradlew test`, format `./gradlew spotlessApply` — with `{{VARIANT}}` placeholders when flavors exist); testing conventions (fakes not mocks, Turbine, Truth); optional final section `## Graphify` (query/explain/update commands + "prefer graphify query over grep for structural questions") marked "include only if the project has graphify installed".

- [ ] **Step 4: Validate + commit**

Frontmatter check; `grep -c '{{PACKAGE}}' skills/new-project/references/gradle-skeleton.md` → ≥3.

```bash
git add skills/new-project && git commit -m "feat: new-project bootstrap workflow skill"
```

---

### Task 11: Plugin README (Vietnamese)

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: everything above; spec §8 (daily workflow) is the content source — transcribe, do not re-invent.

- [ ] **Step 1: Write `README.md`** (Vietnamese)

Sections: (1) plugin là gì — 2 câu; (2) **Cài đặt**: `/plugin marketplace add ~/Documents/GitHub/android-excellence` → `/plugin install android-excellence@android-excellence`; (3) bảng 8 skills + agent (tên, loại, khi nào dùng); (4) **Workflow hằng ngày** — copy 5 mục A–E từ spec §8 (task mới / update feature / log: bỏ log cấu trúc giữ log ý định / khi nào `/clear` / context đầu session), giữ nguyên nội dung, đổi giọng sang hướng dẫn; (5) **Tích hợp** — bảng superpowers/graphify từ spec §7 rút gọn còn 5 dòng chính; (6) CLAUDE.md template cho project có sẵn → trỏ `skills/new-project/references/claude-md-template.md`; (7) Phase sau (spec §11).

- [ ] **Step 2: Validate + commit**

Run: `grep -q "marketplace add" README.md && grep -qi "workflow" README.md && echo OK` → OK.

```bash
git add README.md && git commit -m "docs: Vietnamese README with install guide and daily workflow"
```

---

### Task 12: Structural validation + install & trigger smoke tests

**Files:**
- Create: `scripts/validate.sh`

**Interfaces:**
- Consumes: all skills/agents/manifests.

- [ ] **Step 1: Write `scripts/validate.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
python3 -m json.tool .claude-plugin/plugin.json >/dev/null
python3 -m json.tool .claude-plugin/marketplace.json >/dev/null
for f in skills/*/SKILL.md; do
  head -1 "$f" | grep -qx -- '---' || { echo "FAIL frontmatter: $f"; fail=1; }
  grep -q '^name: ' "$f" || { echo "FAIL name: $f"; fail=1; }
  grep -q '^description: Use when' "$f" || { echo "FAIL description: $f"; fail=1; }
done
[ "$(ls skills | wc -l)" -eq 8 ] || { echo "FAIL: expected 8 skills"; fail=1; }
[ -f agents/android-reviewer.md ] || { echo "FAIL: agent missing"; fail=1; }
grep -q 'skills/android-review/references/checklist.md' agents/android-reviewer.md || { echo "FAIL: agent checklist path"; fail=1; }
[ -f skills/android-review/references/checklist.md ] || { echo "FAIL: checklist missing"; fail=1; }
! grep -rn '~/Documents\|/Users/' skills/ agents/ || { echo "FAIL: local path leaked"; fail=1; }
[ $fail -eq 0 ] && echo "ALL CHECKS PASSED"
exit $fail
```

- [ ] **Step 2: Run it**

Run: `chmod +x scripts/validate.sh && ./scripts/validate.sh`
Expected: `ALL CHECKS PASSED`, exit 0. Fix any failure before continuing.

- [ ] **Step 3: Install smoke test (interactive — report results to user)**

In a NEW Claude Code session in any directory: `/plugin marketplace add ~/Documents/GitHub/android-excellence`, then `/plugin install android-excellence@android-excellence`, restart session; confirm the 8 skills appear in the available-skills list and `android-reviewer` appears among agent types.

- [ ] **Step 4: Trigger smoke tests (interactive, per spec §10 — run in the NIA checkout or any Android project)**

- Prompt: "Write a ViewModel for a simple bookmarks screen." → expect `android-architecture` + `kotlin-conventions` announced/used; output uses UiState sealed interface + `stateIn`, injected dispatchers.
- Create a scratch file with deliberate violations, then run `/android-review` on the uncommitted diff. Violation snippet (put in any `.kt` file in the project):

```kotlin
class BadViewModel : ViewModel() {
    val state = MutableStateFlow<List<String>>(emptyList())          // exposed mutable state
    fun load() {
        GlobalScope.launch(Dispatchers.IO) {                          // GlobalScope + hardcoded dispatcher
            val data = fetchFromNetwork()!!                           // !! + network as source of truth
            state.value = data
        }
    }
}
```

  Expected: ≥5 findings — exposed MutableStateFlow [Blocker], GlobalScope [Blocker], hardcoded dispatcher [Blocker], `!!` [Should fix], network-as-source-of-truth [Should fix] — each with rule ID + file:line. Diff is small → inline path; also test the agent path by asking for a branch review.
- `/android-excellence:new-feature` on a scratch copy of an Android project → structure detected, modules created, build green.
- `/android-excellence:new-project` in an empty scratch dir → skeleton + CLAUDE.md generated, `./gradlew assembleDebug` green.

- [ ] **Step 5: Commit + tag**

```bash
git add scripts && git commit -m "chore: structural validation script" && git tag v0.1.0
```

---

## Self-Review (performed)

- **Spec coverage:** §2 principles → Global Constraints; §3 → Task 1; §4.1–4.5 → Tasks 2–6; §5.3+checklist → Task 7; §6 → Task 8; §5.1 → Task 9; §5.2 → Task 10; §7–§8 → Task 11 (README) + gate/notes embedded in Tasks 5, 7, 9; §10 → Task 12. No gaps.
- **Placeholder scan:** `{{PACKAGE}}`-style tokens in Task 10 are runtime template contracts, not plan placeholders. No TBDs.
- **Consistency:** checklist path identical in Tasks 7, 8, 12; severity vocabulary identical in Tasks 7, 8, 12; rule-ID scheme (`ARCH/MOD/UI/TEST/KT`) defined in Tasks 2–6 and consumed in Task 7; skill count (8) matches Task 12 check.
