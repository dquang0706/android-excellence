# Design System

Rules for splitting design-system components from data-aware composite components, and for theming. Source: Now in Android (NIA) `core/designsystem` and `core/ui` modules.

### UI-1: `core/designsystem` is pure components; `core/ui` is composite components with models

**Rule:** A pure design-system module (`core/designsystem`) wraps Material 3 into themed, reusable components — buttons, icons, loading indicators, backgrounds — and has zero dependency on domain/data types. A composite-component module (`core/ui`) depends on `core/designsystem` *and* the app's model types, and combines DS primitives into feature-agnostic but data-aware components (a news feed item, a card that renders a domain model). `core/designsystem` never imports a domain model; `core/ui` never defines a new visual primitive from scratch — it composes DS primitives.

**Why:** This split lets the design system be reused (and previewed, and screenshot-tested) without pulling in any business data, while still giving features a shared, non-duplicated place to put "renders this domain type as UI" logic instead of every feature reinventing its own card/list-item composable.

**NIA excerpt** (`core/ui/.../NewsFeed.kt`, showing a `core/ui` composite consuming a `core/model` type and a `core/designsystem` component):

```kotlin
// package com.google.samples.apps.nowinandroid.core.ui

fun LazyStaggeredGridScope.newsFeed(
    feedState: NewsFeedUiState,
    onNewsResourcesCheckedChanged: (String, Boolean) -> Unit,
    onNewsResourceViewed: (String) -> Unit,
    onTopicClick: (String) -> Unit,
) {
    when (feedState) {
        NewsFeedUiState.Loading -> Unit
        is NewsFeedUiState.Success -> {
            items(
                items = feedState.feed, // List<UserNewsResource> — a core:model type
                key = { it.id },
                contentType = { "newsFeedItem" },
            ) { userNewsResource ->
                NewsResourceCardExpanded(
                    userNewsResource = userNewsResource,
                    isBookmarked = userNewsResource.isSaved,
                    onClick = { /* ... */ },
                    hasBeenViewed = userNewsResource.hasBeenViewed,
                    onToggleBookmark = { /* ... */ },
                    onTopicClick = onTopicClick,
                    modifier = Modifier.padding(horizontal = 8.dp).animateItem(),
                )
            }
        }
    }
}
```

`newsFeed` lives in `core/ui` precisely because it knows about `UserNewsResource` (a `core/model` type); `NewsResourceCardExpanded`, the component it renders, is built from `core/designsystem` primitives and Material 3 underneath.

**Transfer note:** The module names are NIA's; the rule is the split itself — one layer of pure, model-ignorant components, one layer of composite components that combine those primitives with your app's own domain types. Keep the boundary regardless of what you call the two modules.

> Sync note: this rule intentionally mirrors MOD-1 in the android-modularization skill (skills load independently). If you change one, change both.

---

### UI-2: Design-system components wrap Material 3 with a fixed parameter shape: content slot(s), `modifier`, `enabled`

**Rule:** A design-system component wraps the equivalent Material 3 component and exposes the same conventions: an `onClick`/action callback first, `modifier: Modifier = Modifier` as the first optional parameter, `enabled: Boolean = true` where the underlying component supports it, and content passed as a `@Composable` slot (or a pair of slots, e.g. `text` + `leadingIcon`) rather than raw string/data parameters. Colors and borders inside the wrapper are read from `MaterialTheme.colorScheme.*`, never hardcoded.

**Why:** Matching Material 3's own parameter conventions keeps the wrapped component a drop-in replacement at call sites, so switching from `Button` to `NiaButton` is a rename, not a rewrite — while still centralizing the app's color/border decisions in one place instead of repeating them at every call site.

**NIA excerpt** (`core/designsystem/.../component/Button.kt`, shortened):

```kotlin
@Composable
fun NiaButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    contentPadding: PaddingValues = ButtonDefaults.ContentPadding,
    content: @Composable RowScope.() -> Unit,
) {
    Button(
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
        colors = ButtonDefaults.buttonColors(
            containerColor = MaterialTheme.colorScheme.onBackground,
        ),
        contentPadding = contentPadding,
        content = content,
    )
}

// Overload with text/icon slots instead of a generic content lambda:
@Composable
fun NiaButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    text: @Composable () -> Unit,
    leadingIcon: @Composable (() -> Unit)? = null,
) {
    NiaButton(onClick = onClick, modifier = modifier, enabled = enabled) {
        NiaButtonContent(text = text, leadingIcon = leadingIcon)
    }
}
```

**Transfer note:** The wrapper-around-Material-3 pattern and its parameter order (`onClick`, `modifier`, `enabled`, content slots) apply regardless of the design system's name or how many variants (`NiaOutlinedButton`, `NiaTextButton`, etc.) it ships.

---

### UI-3: Theme composable picks a `colorScheme` and installs it via `MaterialTheme`; consume through `MaterialTheme.*` only

**Rule:** A single theme composable (`NiaTheme`) decides which `ColorScheme` to use — based on dark mode, an alternate brand palette, and dynamic color support — builds a typography object, and installs both into a `MaterialTheme` call wrapping `content`. Everywhere else in the app, colors and text styles are read back out via `MaterialTheme.colorScheme.*` and `MaterialTheme.typography.*` — never by referencing the raw color/typography values directly.

**Why:** Centralizing the light/dark/dynamic decision in one composable means every screen automatically follows the current theme without each one re-deriving it, and consuming exclusively through `MaterialTheme.*` is what makes dark mode, dynamic color, and future re-theming a one-file change instead of a find-and-replace across the app.

**NIA excerpt** (`core/designsystem/.../theme/Theme.kt`, shortened):

```kotlin
@Composable
fun NiaTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    androidTheme: Boolean = false,
    disableDynamicTheming: Boolean = true,
    content: @Composable () -> Unit,
) {
    val colorScheme = when {
        androidTheme -> if (darkTheme) DarkAndroidColorScheme else LightAndroidColorScheme
        !disableDynamicTheming && supportsDynamicTheming() -> {
            val context = LocalContext.current
            if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
        }
        else -> if (darkTheme) DarkDefaultColorScheme else LightDefaultColorScheme
    }
    // ...gradientColors / backgroundTheme / tintTheme derived from colorScheme via CompositionLocalProvider

    MaterialTheme(
        colorScheme = colorScheme,
        typography = NiaTypography,
        content = content,
    )
}
```

**Transfer note:** The dark/Android-brand/dynamic three-way branch is NIA's own product decision; the shape — one theme composable choosing a `ColorScheme` and `Typography`, installed via `MaterialTheme`, consumed everywhere through `MaterialTheme.*` — applies to any Compose app's theme, however many variants it supports.

---

### UI-4: A catalog app renders every design-system component for visual/manual check

**Rule:** Maintain a small, separate application module whose only job is to display every design-system component (and key composite components) on screen, so a person can visually verify the design system without navigating the full app. NIA's is `app-nia-catalog` — it depends only on `core:designsystem`, `core:ui`, and their transitive `core` dependencies (`core:model`, `core:analytics`), never on any `feature` module.

**Why:** A catalog gives a fast, isolated place to eyeball every component in every theme/state combination (light/dark, enabled/disabled) without deep-linking through the real app's navigation — useful for design review and for catching visual regressions early.

**Transfer note:** The specific module name and dependency list are NIA's; the pattern — a minimal, feature-free "component gallery" app module depending only on the design-system and composite-component layers — applies to any Compose app's design system, independent of what the DS components are called.

---

## Sources

- `core/designsystem/src/main/kotlin/.../component/Button.kt`
- `core/designsystem/src/main/kotlin/.../theme/Theme.kt`
- `core/ui/src/main/kotlin/.../NewsFeed.kt`
- `app-nia-catalog/` module (dependency graph, `README.md`)
