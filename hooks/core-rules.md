# Android workflow (android-excellence)

Three checkpoints apply to every Kotlin change, including small fixes and subagent work:

1. **Load** the matching skill before editing Kotlin or Gradle Kotlin files.
2. **Verify** before review: build, test, and exercise the changed flow (`android-verify`).
3. **Format, then review** the final content of each changed file before committing (`android-review`). A hook blocks commits of unreviewed Kotlin.

Load `android-excellence:kotlin-conventions` for all Kotlin work, plus the skill for the file:

| File | Skill (prefix `android-excellence:`) |
|---|---|
| `*.gradle.kts` | `android-modularization` |
| Under `test/` or `androidTest/` | `android-testing` |
| Contains `@Composable` | `android-compose` |
| `*ViewModel`, `*Repository`, `*UseCase`, `*DataSource`, `*Dao` | `android-architecture` |

Blocker rules (the skills hold the reasons and the rest):

- MOD-1: `core` modules never depend on `feature` or `app`; code shared by features moves to `core`.
- MOD-2: a feature `impl` module never imports another feature's `impl`.
- MOD-3: a feature `api` module holds navigation keys only.
- ARCH-3: no Android framework types in a ViewModel, except `SavedStateHandle`.
- ARCH-5: a ViewModel never exposes mutable state; events are functions.
- UI-7: only the route-level composable receives the ViewModel.
- KT-1: inject dispatchers; never hardcode `Dispatchers.*` in a ViewModel or repository.
- KT-2: never use `GlobalScope`.
- TEST-1: write fakes that implement the real interface; no mocking frameworks.
- TEST-7: never commit screenshot baselines generated on a workstation.

Do not write fast-moving APIs (AGP, KSP, Navigation 3, adaptive layouts) from memory: check with `android docs search`, or developer.android.com.

Keep the project's own module layout; its `CLAUDE.md` wins where it differs.

In a subagent, review inline before committing. Never set `AE_SKIP_REVIEW` unless the user asked to skip the review.
