---
name: android-compose
description: Use when writing or modifying Jetpack Compose UI — screens, components, theming, previews, or any file containing @Composable — enforces stateless composables, state hoisting, design-system components, and Material 3 patterns.
---

# Android Compose

## Core principles

- **Two-layer screens.** A route-level composable takes the `ViewModel` and collects its state with `collectAsStateWithLifecycle()`; it does no layout work itself. A screen-level composable (often `internal`) takes only plain state parameters and lambda callbacks — no `ViewModel` reference at all. The screen-level composable is what's testable and previewable.
- **Never pass the `ViewModel` deeper than the route level.** Only the route-level composable may hold a `ViewModel` reference. Every composable it calls receives plain state and lambdas, never the `ViewModel` itself.
- **`modifier: Modifier = Modifier` is the first optional parameter of every public composable.** It comes after required parameters and before any other optional parameter, so callers can always supply layout modifiers positionally-consistently and the composable stays embeddable anywhere.
- **Use design-system components and theme tokens, never hardcoded values.** Call design-system components (`NiaButton`, etc.) instead of raw Material 3 components, and read colors/typography through `MaterialTheme.colorScheme.*` / `MaterialTheme.typography.*` — never a literal `Color(0xFF...)` or a hardcoded `sp`/`dp` style value.
- **Every screen-level composable and design-system component has a `@Preview`.** Previews are not an afterthought added "later" — they're how a stateless, hoisted composable gets verified without running the app, and they're only possible because the composable takes plain state instead of a `ViewModel`.

## Red flags

| Thought | Reality |
|---|---|
| "I'll pass the ViewModel down, it's easier" | Only the route-level composable touches the `ViewModel`. Everything below takes plain state + lambdas. |
| "I'll just use Color(0xFF...) here" | Use `MaterialTheme.colorScheme.*` tokens — a hardcoded color skips theming and breaks dark mode / dynamic color. |
| "I'll add the @Preview later" | Add it now — a composable without a preview usually means it wasn't hoisted cleanly enough to preview in the first place. |
| "This list doesn't need a key, index is fine" | `LazyColumn`/`LazyVerticalGrid`/`LazyVerticalStaggeredGrid` items need a stable `key`, or item reuse and animations break on reorder. |
| "collectAsState is simpler" | Use `collectAsStateWithLifecycle()` — plain `collectAsState()` keeps collecting while the UI is backgrounded. |

## Reference map

| File | Covers |
|---|---|
| `references/design-system.md` | `core/designsystem` vs `core/ui` split, `NiaButton`/`NiaTheme` excerpts, catalog app pattern — rules UI-1..UI-4 |
| `references/patterns.md` | Lazy list keys, `remember`/`derivedStateOf`, `collectAsStateWithLifecycle`, adaptive layouts, edge-to-edge insets — rules UI-5..UI-9 |

**Check current docs first.** Adaptive layouts, Material 3 and Navigation 3 change quickly. Before using an API you are not certain about, run `android docs search "<topic>"` and `android docs fetch <kb URL>` if the `android` CLI is installed; otherwise read developer.android.com. The project's own versions decide which API applies.

Read `design-system.md` before adding or consuming a design-system component; read `patterns.md` before writing list, state-collection, or adaptive-layout code in a screen.
