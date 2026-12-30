---
name: android-modularization
description: Use when creating Gradle modules, adding dependencies, or editing any *.gradle.kts file (build.gradle.kts, settings.gradle.kts) or version catalog in an Android project — enforces module dependency rules and convention plugins.
---

# Android Modularization

## The dependency rules table

This is the heart of the skill — check every new module dependency against it before adding it.

| From | May depend on | Never |
|---|---|---|
| `app` | any `feature:*:api`/`impl`, any `core` | — |
| `feature:X:impl` | `feature:Y:api`, needed `core` | any other `feature:*:impl` |
| `feature:X:api` | minimal `core` (navigation types) | any other feature |
| `core:*` | other `core` modules | `feature:*`, `app` |

## Principles

- **A class used by one feature stays in that feature.** Don't pre-emptively move something to `core` "just in case" — that's speculative generality and it bloats the shared surface.
- **When a class becomes shared, move it to the fitting `core` module** — not to whichever feature happened to create it first. A second feature depending on another feature's `impl` module to reach that class is a dependency-rule violation, not a shortcut.
- **A feature's `api` module holds only navigation keys** — nothing else. See `ForYouNavKey.kt`, a small `@Serializable` type implementing `NavKey`. This is what lets other features navigate to it without depending on its `impl`.
- **Build config duplication goes into convention plugins, not copy-paste.** If two `build.gradle.kts` files share the same `android { ... }` block or dependency set, that's a signal to add or reuse a plugin in `build-logic/convention`, not to copy the block a third time.

## Red flags

| Thought | Reality |
|---|---|
| "I'll just this once import another feature's impl" | Never allowed. `feature:X:impl` may only depend on other features' `api` modules, never their `impl`. |
| "I'll put the shared model in the feature that made it first" | Shared code belongs in a `core` module, owned by no single feature. |
| "I'll copy the android block from another module's build.gradle.kts" | Build config duplication belongs in a convention plugin in `build-logic/convention`, applied by both modules. |

## Reference map

| File | Covers |
|---|---|
| `references/module-catalog.md` | `core:*` module responsibilities, the feature `api`/`impl` split, the `Navigator` cross-feature navigation pattern — deep links — rules MOD-1..MOD-4, MOD-11 |
| `references/convention-plugins.md` | `build-logic/convention`, writing/registering/using a convention plugin, the NIA plugin menu, version catalog structure, strict Gradle settings, version upgrades — rules MOD-5..MOD-10, MOD-12 |

**Check current docs first.** AGP, Gradle, KSP and Navigation 3 change quickly, and these references can be older than the project. Before using an API you are not certain about, run `android docs search "<topic>"` and `android docs fetch <kb URL>` if the `android` CLI is installed; otherwise read developer.android.com. The project's own versions decide which API applies.

Read `module-catalog.md` before deciding where a new class or module belongs; read `convention-plugins.md` before adding or editing a `build.gradle.kts`, `settings.gradle.kts`, or version catalog entry.
