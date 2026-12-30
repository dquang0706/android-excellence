# Module Catalog

Responsibilities of NIA's `core:*` modules, and the feature `api`/`impl` split. Source: Now in Android (NIA) `docs/ModularizationLearningJourney.md` and the `core/` module tree.

### MOD-1: `core` modules are common libraries — data/utility, never UI flow or feature logic

**Rule:** A `core` module holds auxiliary code and dependencies shared across two or more `feature` modules or `app`. It may depend on other `core` modules, but never on `feature:*` or `app`. If a class is used by exactly one feature, it stays in that feature's module — it does not get promoted to `core` "for consistency."

**Why:** `core` sits below `feature` in the dependency graph. If a `core` module depended on `feature`, every feature would transitively depend on every other feature through `core`, destroying the whole point of modularization — a change in one feature could ripple into an unrelated feature's build without an explicit import.

**NIA module catalog** (from `ModularizationLearningJourney.md` and `ls core/`), one line each — what belongs, what does not:

| Module | What belongs | What does not |
|---|---|---|
| `core:model` | Pure JVM/Kotlin data classes shared app-wide (`Topic`, `Episode`, `NewsResource`) — zero Android dependencies | Android framework types, business logic, DI annotations |
| `core:common` | Cross-cutting utilities: `Result` wrapper, `NiaDispatchers`, DI qualifiers | Feature-specific logic, network/DB code |
| `core:network` | Making network requests, remote data source (`RetrofitNiaNetworkApi`) | Local persistence, UI, feature state |
| `core:database` | Room local database storage (`NiaDatabase`, DAOs, migrations) | Network calls, feature UI |
| `core:datastore` (+ `-proto`, `-test`) | Persistent preference storage via proto DataStore (`NiaPreferences`, serializer); `-proto` holds the `.proto` schema module, `-test` holds fakes for tests | Network/Room code, feature UI |
| `core:data` (+ `-test`) | Repositories fetching data from multiple sources for use by features (`TopicsRepository`); `-test` holds fakes/test doubles of those repositories | UI rendering, ViewModels |
| `core:domain` | Optional use cases combining repositories, reused by ≥2 ViewModels | Repository implementations, UI state |
| `core:designsystem` | Core UI building blocks and theme (`NiaIcons`, `NiaButton`, `NiaTheme`) — no data-layer dependency | Anything that reads app data/models |
| `core:ui` | Composite UI components rendering app models, shared across features (`NewsFeed`, `NewsResourceCardExpanded`) — unlike `designsystem`, it depends on the data layer | Screen-specific one-off composables |
| `core:navigation` | Cross-feature navigation contracts: `Navigator`, `NavigationState` | Feature-specific screen routes |
| `core:analytics` | Analytics event logging abstraction | Feature business logic |
| `core:notifications` | Notification posting abstraction | Feature business logic |
| `core:testing` | Shared test dependencies, repositories, and util classes (`NiaTestRunner`, `TestDispatcherRule`) | Production code |
| `core:screenshot-testing` | Shared Roborazzi screenshot-test scaffolding | Production code |

**Transfer note:** The specific module names are NIA's; the shape generalizes — one JVM-only model module, one utility module, one module per infrastructure concern (network, local DB, preferences), one design-system module split from a data-aware UI-components module, one navigation-contracts module. Rename to fit your domain, but keep `core` modules ignorant of `feature` and `app`.

> Sync note: this rule intentionally mirrors UI-1 in the android-compose skill (skills load independently). If you change one, change both.

---

### MOD-2: Every feature is split into `api` (navigation keys only) and `impl` (everything else)

**Rule:** A feature is not a single Gradle module — it is two: `feature:X:api`, which contains only navigation keys, and `feature:X:impl`, which contains the screen, ViewModel, and all other feature code. `feature:X:api` must not depend on any other feature's `api` or `impl`. `feature:X:impl` may depend on other features' `api` modules, but never their `impl` modules. Both submodules depend only on the `core` modules they actually need.

**Why:** Splitting `api` out lets other features (and `app`) navigate to a feature without pulling in its full implementation, screens, and transitive dependencies — the `api` module is small and stable, while `impl` can change freely without forcing a rebuild of unrelated features that merely navigate to it.

**NIA excerpt** (`feature/foryou/api/build.gradle.kts`):

```kotlin
plugins {
    alias(libs.plugins.nowinandroid.android.feature.api)
}

android {
    namespace = "com.google.samples.apps.nowinandroid.feature.foryou.api"
}

dependencies {
    api(projects.core.navigation)
}
```

**NIA excerpt** (`feature/foryou/impl/build.gradle.kts`, shortened):

```kotlin
plugins {
    alias(libs.plugins.nowinandroid.android.feature.impl)
    alias(libs.plugins.nowinandroid.android.library.compose)
    alias(libs.plugins.roborazzi)
}

android {
    namespace = "com.google.samples.apps.nowinandroid.feature.foryou.impl"
    testOptions.unitTests.isIncludeAndroidResources = true
}

dependencies {
    implementation(projects.core.domain)
    implementation(projects.core.notifications)
    implementation(projects.feature.foryou.api)
    implementation(projects.feature.topic.api)
    // ...remaining test-only and compose-activity dependencies
}
```

Note `impl` depends on `feature.foryou.api` (its own api) and `feature.topic.api` (another feature's api, for cross-navigation) — never on `feature.topic.impl`.

**Transfer note:** The `api`/`impl` split and the convention-plugin names are NIA-specific; the underlying rule — a small navigation-contract module plus a full implementation module, wired through convention plugins — applies to any Gradle multi-module Android app regardless of DI or navigation library.

---

### MOD-3: `api` modules hold navigation keys, not navigation logic

**Rule:** The entire content of a feature's `api` module is one or a few navigation key types — typically a `@Serializable` object or data class implementing the navigation library's key/route contract. No screens, ViewModels, or business logic live here.

**Why:** A navigation key is pure data — it identifies a destination without knowing how to render it. Keeping `api` to just this means any other feature can declare "navigate to X" by depending on a few-line module, without pulling in X's UI, ViewModel, or any of X's own dependencies.

**NIA excerpt** (`ForYouNavKey.kt`, full file):

```kotlin
package com.google.samples.apps.nowinandroid.feature.foryou.api.navigation

import androidx.navigation3.runtime.NavKey
import kotlinx.serialization.Serializable

@Serializable
data class ForYouNavKey(
    val linkedNewsResourceId: String? = null,
) : NavKey
```

**Transfer note:** The `NavKey` interface is specific to Navigation 3; under Navigation Compose (2.x) the equivalent would be a `@Serializable` route data class/object used as a type-safe destination. Either way, the module's job is the same: expose an identifier, not behavior.

---

### MOD-4: Cross-feature navigation goes through `Navigator.navigate(NavKey)`, never a direct feature reference

**Rule:** To navigate from one feature to another, inject/obtain the shared `Navigator` and call `navigate(key)` with the target feature's `NavKey` (from that feature's `api` module). A feature must never hold a direct reference to another feature's screen or ViewModel to trigger navigation.

**Why:** This is the mechanism that makes the `api`/`impl` split work in practice — the calling feature only needs the tiny `api` module (for the `NavKey` type) and the shared `core:navigation` module (for `Navigator`), never the target feature's `impl`. The `Navigator` centralizes back-stack manipulation so individual features don't reimplement navigation-stack logic.

**NIA excerpt** (`core/navigation/.../Navigator.kt`, shortened):

```kotlin
class Navigator(val state: NavigationState) {

    /**
     * Navigate to a navigation key
     */
    fun navigate(key: NavKey) {
        when (key) {
            state.currentTopLevelKey -> clearSubStack()
            in state.topLevelKeys -> goToTopLevel(key)
            else -> goToKey(key)
        }
    }

    fun goBack() {
        when {
            !state.isAtTopLevel -> state.currentSubStack.removeLastOrNull()
            state.currentTopLevelKey == state.startKey -> error("You cannot go back from the start route")
            else -> state.topLevelStack.removeLastOrNull()
        }
    }

    // ...goToKey/goToTopLevel/clearSubStack manage the top-level vs. sub back stacks
}
```

A caller in another feature only needs: `navigator.navigate(ForYouNavKey())` — it imports `ForYouNavKey` from `feature:foryou:api` and `Navigator` from `core:navigation`, and never touches `feature:foryou:impl`.

**Transfer note:** `NavKey`/`NavigationState` are Navigation 3 types; under a different navigation library the same rule applies through whatever the library's type-safe destination object is (e.g. a `NavController.navigate(route)` call with a route class imported from the target feature's `api` module). The architectural point — route through a shared navigator using a key type from the target's `api` module — is library-agnostic.

---

### MOD-11: A deep link becomes a `NavKey` at the activity, then follows normal navigation

**Rule:** Match an incoming URI against the target feature's `NavKey` in the activity, and pass the resulting key to the navigation state. Feature screens receive a key, never an `Intent` or a URI. Match only on first creation, not when the activity is recreated.

**Why:** One place decides which links the app accepts, and a screen opened from a link behaves the same as one opened from inside the app. Matching again after a rotation would send the user back to the link's target.

**Example** (Navigation 3 1.2+, condensed from NIA's `MainActivity.kt`):

```kotlin
// feature:article:api
@Serializable
data class ArticleNavKey(val articleId: String) : NavKey

// app: MainActivity.kt
private val articleDeepLinkMatcher = UriDeepLinkMatcher(
    uriPattern = DeepLinkUri("https://www.example.com/article/{articleId}"),
    serializer = ArticleNavKey.serializer(),
)

// in onCreate()
val deepLinkKey = if (savedInstanceState == null) {
    intent.data?.let { uri -> articleDeepLinkMatcher.match(DeepLinkRequest(uri.toString()))?.key }
} else {
    null
}
// The start destination stays below the target, so Back works.
val startStack = listOfNotNull(HomeNavKey, deepLinkKey)
```

- With several patterns, collect every match and take the best: `matchers.mapNotNull { it.match(request) }.maxOrNull()?.key`.
- Declare an `intent-filter` with `VIEW`, `DEFAULT` and `BROWSABLE` in the app manifest. Add `android:autoVerify="true"` and host `assetlinks.json` if links should open without a chooser.
- **Treat the arguments as untrusted input.** Anyone can send a link, and `…/article/` matches the pattern above with an empty `articleId`. Validate IDs, handle "not found", and never perform an action such as a purchase or a deletion just because a link was opened.
- Handle `onNewIntent` as well if the activity uses `singleTop` or `singleTask`.
- Matching uses `android.net.Uri`, so unit tests need Robolectric.

**Transfer note:** Navigation Compose (2.x) has the same idea in `navDeepLink<Route>(basePath = …)`. For other Navigation 3 patterns, use the dedicated `navigation-3` skill if installed.

---

## Sources

- `docs/ModularizationLearningJourney.md`
- `feature/foryou/api/build.gradle.kts`, `feature/foryou/impl/build.gradle.kts`
- `feature/foryou/api/src/main/kotlin/.../navigation/ForYouNavKey.kt`
- `core/navigation/src/main/kotlin/.../Navigator.kt`
- `app/src/main/kotlin/.../MainActivity.kt` (deep links)
- `core/` module directory listing
