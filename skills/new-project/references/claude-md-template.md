# CLAUDE.md Template

Copy-paste source for the `CLAUDE.md` the `new-project` skill writes into the generated
project's root. Modeled on Now in Android's own `AGENTS.md` sections, trimmed to what a
freshly bootstrapped minimal skeleton actually has — don't describe modules or commands the
project doesn't contain. Fill in `{{PACKAGE}}`, `{{APP_NAME}}`, and `{{VARIANT}}` (only if
flavors were requested), and edit the module table to match what was actually generated.

---

```markdown
# {{APP_NAME}}

<!-- One-liner: what this app does. Replace this line. -->
{{APP_NAME}} is a native Android application written in Kotlin.

## Workflow

Every Kotlin change goes through three checkpoints:

1. **Load** the matching `android-excellence` skill before editing.
2. **Verify** with `android-verify`: build, test, and exercise the changed flow.
3. **Review** with `android-review` before committing; it runs the formatter first. A hook blocks unreviewed Kotlin.

## Architecture

- **UI:** Jetpack Compose with Material 3.
- **State management:** Unidirectional Data Flow (UDF) — `ViewModel`s expose UI state as
  `StateFlow`, screens collect with `collectAsStateWithLifecycle`.
- **Dependency injection:** Hilt.
- **Navigation:** <!-- fill in once a navigation library is chosen; the skeleton ships one
  feature module with no nav graph yet. -->
- **Data:** <!-- "No data layer yet — core/model only" OR, if network/database were
  requested: "Repository pattern in core/data, backed by Retrofit (core/network) and/or
  Room (core/database)." -->
- **Build:** Convention plugins in `build-logic/convention`, applied by ID from each
  module's `build.gradle.kts`. See `android-modularization` for the pattern this follows.

## Modules

<!-- Keep only the rows that exist in this project. -->

| Module | Purpose |
|---|---|
| `app` | Application entry point, `MainActivity`, wires feature modules together |
| `core:model` | Plain Kotlin data classes shared across features |
| `core:designsystem` | Compose theme, reusable UI components |
| `feature:sample` | Sample feature module — rename or replace as the project grows |
| `core:data` | Repository layer (only if network or database was requested) |
| `core:network` | Retrofit/OkHttp networking (only if needs-network was requested) |
| `core:database` | Room persistence (only if needs-database was requested) |

## Commands

- Build: `./gradlew assembleDebug`<!-- or `./gradlew assemble{{VARIANT}}Debug` if flavors exist -->
- Run local tests: `./gradlew test`<!-- or `./gradlew {{VARIANT}}Test` if flavors exist -->
- Run a single test: `./gradlew test --tests "{{PACKAGE}}.SomeTestClass"`
- Format: `./gradlew spotlessApply` <!-- omit this line if the spotless block wasn't added -->

## Testing conventions

- **Fakes, not mocks.** Prefer a hand-written fake implementation of a repository/data
  source over a mocking framework — fakes are reused across tests and behave like the real
  thing under composition.
- **[Turbine](https://github.com/cashapp/turbine)** for asserting on `Flow` emissions from
  `ViewModel` state.
- **[Truth](https://github.com/google/truth)** for assertions (`assertThat(...)`) instead of
  raw JUnit `assert*`.
- Tests for a `ViewModel` live alongside it in the module's `test` source set; UI/screenshot
  tests only if the project has added Roborazzi (not part of this skeleton by default).

## Adding to this project

- New feature module → use the `new-feature` skill.
- New Gradle module, dependency, or convention plugin change → follow the rules in
  `android-modularization` before editing `settings.gradle.kts` or any `build.gradle.kts`.
- Compose UI conventions → `android-compose`. Kotlin style → `kotlin-conventions`.

<!--
## Graphify

Include this section only if the project has graphify installed (a graph.json/graphify-out
artifact exists in the repo). Delete it entirely otherwise — an absent tool documented as
present is worse than no mention.

- Query the codebase structurally: `graphify query "<question>"`
- Explain a specific symbol: `graphify explain "<ClassOrFunctionName>"`
- Refresh the graph after structural changes: `graphify update`
- Prefer `graphify query` over `grep`/`find` for structural questions (e.g. "who calls X",
  "what depends on module Y") — it understands the dependency graph instead of just
  matching text.
-->
```
