---
name: new-feature
description: Use when scaffolding a new feature module in an Android project — creates api/impl modules or matches existing structure, ViewModel, screen, navigation wiring, and test skeletons following Now in Android patterns.
---

# New Feature

Scaffolds a new feature module: navigation key, ViewModel, screen, DI wiring, and test
skeletons. This is an **implementation-phase** skill — it assumes the feature has already
been through requirements and design. It does not replace, and does not duplicate, the
domain rules in `android-architecture`, `android-modularization`, `android-compose`,
`android-testing`, and `kotlin-conventions` — it applies them and points to them by name.

## Procedure

### 1. Gate: requirements/design must already be agreed

This skill scaffolds code from an already-agreed feature shape. It is not a discovery tool.

Ask yourself: has the user already agreed on what this feature does — its screens, its data
dependencies, its scope — in this conversation or a linked spec/plan?

- **If yes:** continue to step 2.
- **If no, or unclear:** STOP. Do not scaffold anything yet. Run `superpowers:brainstorming`
  first to establish requirements and design. Only return to this skill once that's settled.
  Do not skip this gate to save time — scaffolding the wrong shape is more expensive to undo
  than asking first.

### 2. Ask for feature shape (one question)

Ask a single message covering all of:
- **Feature name** (used for the module name, package suffix, and class prefix — e.g. `bookmarks` → `feature/bookmarks`, `BookmarksViewModel`, `BookmarksScreen`).
- **Screens** — how many, and their relationship (single screen, list + detail, tabs, etc.).
- **Data dependencies** — which `core` modules or repositories this feature reads or writes (e.g. `core:data`, a specific repository, network vs. local-only).

Do not proceed to scaffolding on assumptions — wait for the answer.

### 3. Detect existing project structure

Before writing anything, learn how this specific project is actually shaped. Never assume
the Now in Android (NIA) layout applies.

- **If `graph.json` or `graphify-out/` exists in the project:** use it first —
  `graphify query "app navigation host"` to find where features are wired in, and
  `graphify explain "<ExistingFeatureViewModel-or-similar>"` on an existing feature to see
  its shape.
- **Else:** Glob `feature/*/` (and `feature/*/*/` for possible api/impl splits), and Grep for
  `NavHost|NavDisplay|entryProvider` to find the navigation graph and existing feature
  registration patterns.

From what you find, decide:
- Does the project split features into `api`/`impl` modules, or use a single flat module per feature?
- Does it use convention plugins (`build-logic/`) or per-module `build.gradle.kts` boilerplate?
- Does it use a version catalog (`libs.versions.toml`)?
- Does it have a DI module pattern per feature, or a different composition pattern?

**Match what exists. Never impose the NIA `api`/`impl` layout on a project that isn't shaped
that way.** Regardless of layout, apply the *dependency principles* from `android-modularization`
(dependency direction, what a feature module may and may not depend on, api/impl boundary
purpose) — those principles are layout-independent even when the concrete module split isn't NIA's.

### 4. Scaffold

**NIA-shaped projects** (api/impl split confirmed in step 3):

- `feature/<name>/api/build.gradle.kts` — using the project's feature-api convention plugin.
- `feature/<name>/api` — `<Name>NavKey` (navigation key/route type for this feature).
- `feature/<name>/impl/build.gradle.kts` — using the project's feature-impl convention plugin.
- `feature/<name>/impl` — `<Name>ViewModel`: `UiState` sealed interface (e.g. `Loading` /
  `Success` / `Error` variants, per the project's existing convention) and a `stateIn`-backed
  state flow, per `android-architecture`.
- `feature/<name>/impl` — `<Name>Screen`: route-level composable (collects state, hoists
  events) plus screen-level stateless composable (pure UI, previewable), per `android-compose`.
- `feature/<name>/impl` — DI module, only if the project's existing features wire dependencies
  through a per-feature DI module (match what step 3 found; don't invent one if the project
  doesn't use this pattern).

**Non-NIA-shaped projects:** produce the same artifacts — nav key, ViewModel with UiState +
`stateIn`, route/screen-level composable split, DI wiring if applicable — inside the project's
own existing module/package layout, not NIA's. The content follows `android-architecture` and
`android-compose`; only the file/module placement follows the project's own convention.

### 5. Register

- Add the new module(s) to `settings.gradle.kts` (`include(...)`).
- Wire the new nav key into the app's `NavHost` / `NavDisplay` / `entryProvider` (whichever
  the project uses, per step 3's findings).
- Add the new feature module(s) as a dependency of `app` (or the aggregating module that
  currently depends on sibling features).

### 6. Test skeletons

Per `android-testing`:
- `<Name>ViewModelTest` — use existing fakes for this feature's dependencies; if a needed fake
  doesn't exist yet in the project's testing module, create it there rather than mocking.
- Screenshot test for `<Name>Screen` — only if the project already has Roborazzi configured
  (check `build.gradle.kts` / version catalog from step 3); skip silently if it doesn't.

### 7. Verify

- Read the project's `CLAUDE.md` (repo root) to find the real build command and variant for
  this project — do not guess a generic Gradle invocation.
- Run the build for the new module(s), e.g. `./gradlew :feature:<name>:impl:assembleDemoDebug`
  substituted with whatever variant `CLAUDE.md` documents.
- Run `spotlessApply` (or the project's equivalent formatter task) if the project has one
  configured.
- Report back: files created (as a list), and the build result (pass/fail, with the failing
  output if it failed).
