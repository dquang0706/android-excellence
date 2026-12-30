---
name: new-project
description: Use when bootstrapping a new Android project from scratch — creates a minimal Gradle skeleton with convention plugins, version catalog, core and feature module structure, and a project CLAUDE.md.
---

# New Project

Bootstraps a **minimal** greenfield Android project: convention-plugin build logic, a
version catalog, and just enough modules to compile and run one sample feature. This is
deliberately NOT a full copy of Now in Android (NIA) — YAGNI governs every decision here.
Don't add flavors, Firebase, WorkManager, baseline profiles, or extra core modules unless
the user asked for them. `android-modularization` explains *why* convention plugins and the
dependency rules look this way; this skill only generates the files.

## Procedure

### 1. Ask project shape (one question, multi-part)

Ask a single message covering all of:
- **Package name** (e.g. `com.example.myapp`) — used as `{{PACKAGE}}` everywhere.
- **App name** (human-readable, e.g. "My App") — used as `{{APP_NAME}}`.
- **Minimum SDK** (`{{MIN_SDK}}`) — if unsure, default to `24`.
- **Needs network?** (yes/no) — adds `core/network`.
- **Needs local database?** (yes/no) — adds `core/database`.

Do not scaffold anything until this is answered.

### 2. Decide module set (YAGNI)

Always create:
- `app`
- `core/model`
- `core/designsystem`
- one sample feature module (e.g. `feature/sample`)

Add only if answered yes in step 1:
- needs network → `core/network`
- needs database → `core/database`
- either yes → `core/data` (repository layer sits between `core/network`/`core/database` and features)

Do **not** create `core/data-test`, `core/testing`, `core/analytics`, `core/datastore`,
benchmarks, screenshot testing, or an `api`/`impl` split per feature — that's NIA's full
shape, not this skeleton's. A single feature module is enough until the project actually
grows a second feature (at which point `new-feature` and `android-modularization` take over).

### 3. Generate the Gradle skeleton

Read `references/gradle-skeleton.md` and write each templated file to the new project,
substituting `{{PACKAGE}}`, `{{APP_NAME}}`, `{{MIN_SDK}}` (and `{{VARIANT}}` only if flavors
were explicitly requested — this skeleton has none by default). This produces:

- `settings.gradle.kts`, `gradle/libs.versions.toml`
- `build-logic/settings.gradle.kts`, `build-logic/convention/build.gradle.kts`
- 4 convention plugins (`android-application`, `android-library`, `android-feature`, `hilt`)
  plus the shared `KotlinAndroid.kt` configure function
- root `build.gradle.kts`
- one `build.gradle.kts` per module type actually used (app / core library / feature)
- `AndroidManifest.xml`, `MainActivity`, a theme stub

Skip any block in the reference file gated behind "only if network/database/flavors" that
doesn't apply to this project's answers from step 1.

### 4. Generate CLAUDE.md

Read `references/claude-md-template.md` and write `CLAUDE.md` at the project root, filling
in the module table and commands to match the actual modules created in step 2-3. Omit the
`## Graphify` section unless graphify is actually installed (see step 6).

### 5. Verify the build is green

Run `./gradlew assembleDebug` (or the flavor-specific variant, e.g.
`./gradlew assemble{{VARIANT}}Debug`, only if flavors were requested). This must succeed
before handing off — a skeleton that doesn't compile is worse than no skeleton. If it fails,
fix the generated files and re-run; do not hand off a red build. Then follow `android-verify`
to launch the app once, or report that no device was available.

### 6. Suggest, don't run

After a green build, suggest as next steps — do not execute them yourself:
- `git init`, then `android-review`, then an initial commit (the review ledger needs a Git
  repository, and commits of unreviewed Kotlin are blocked)
- Installing graphify, if the user wants structural-query support for this codebase later
  (optional, a per-project decision — not required for the skeleton to work)

## Reference map

| File | Covers |
|---|---|
| `references/gradle-skeleton.md` | Copy-paste template versions of every Gradle/Kotlin file this skill generates |
| `references/claude-md-template.md` | Template for the generated project's own `CLAUDE.md` |
