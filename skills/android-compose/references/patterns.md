# Compose Patterns

Rules for lazy lists, derived/remembered state, lifecycle-aware collection, and adaptive layouts. Source: Now in Android (NIA) `feature/foryou` and `app` modules.

### UI-5: Lazy list items need a stable `key` (and `contentType` when the list mixes item shapes)

**Rule:** Every `items(...)` call inside a `LazyColumn`, `LazyVerticalGrid`, or `LazyVerticalStaggeredGrid` supplies a stable `key` derived from the data (an ID), not the list index. When a single lazy scope emits more than one kind of item (a header, a card, a spacer), also supply `contentType` so Compose doesn't try to reuse a composition slot across incompatible item shapes.

**Why:** A stable `key` lets Compose track which on-screen item corresponds to which data element across recompositions and list mutations — without it, insertions/removals/reorders cause incorrect item reuse, lost scroll position, and broken item animations. `contentType` further tells the lazy layout which items are actually interchangeable for slot reuse, avoiding wasted recomposition when adjacent items have different shapes.

**NIA excerpt** (`core/ui/.../NewsFeed.kt`, list items with `key` + `contentType`):

```kotlin
items(
    items = feedState.feed,
    key = { it.id },
    contentType = { "newsFeedItem" },
) { userNewsResource ->
    NewsResourceCardExpanded(userNewsResource = userNewsResource, /* ... */)
}
```

**NIA excerpt** (`ForYouScreen.kt`, a differently-typed item in the same staggered-grid scope, tagged with its own `contentType`):

```kotlin
item(span = StaggeredGridItemSpan.FullLine, contentType = "onboarding") {
    OnboardingSection(/* ... */)
}
```

**Transfer note:** `key`/`contentType` are core Compose Foundation APIs — they apply identically to any lazy layout, independent of what's rendering inside each item or which backend/DI stack supplies the list data.

---

### UI-6: Use `remember` for expensive/stateful values scoped to a composable; `derivedStateOf` for values computed from other state

**Rule:** Wrap a value that's expensive to create or that must survive recomposition (a `LazyStaggeredGridState`, a scroll state, a formatter) in `remember { ... }` so it's built once per composition, not on every recomposition. When a value is *computed from* other Compose state and would otherwise trigger downstream recomposition on every tick of the source state, wrap the computation in `remember { derivedStateOf { ... } } ` so recomposition only fires when the derived result actually changes.

**Why:** Without `remember`, a value is rebuilt every recomposition, which is wasteful for anything non-trivial to construct and breaks identity-sensitive state (like scroll position) that needs to persist across recompositions. `derivedStateOf` exists for the narrower case where the *source* state changes far more often than the *derived* value should — reading it directly would recompose on every source tick even though the visible output rarely changes.

**NIA excerpt** (`ForYouScreen.kt`, state remembered once per composition):

```kotlin
val state = rememberLazyStaggeredGridState()
val scrollbarState = state.scrollbarState(
    itemsAvailable = itemsAvailable,
)
```

**Transfer note:** `remember` and `derivedStateOf` are core Compose runtime APIs with no dependency on navigation, DI, or networking choices — the rule of "remember what's expensive to rebuild, derive what's expensive to recompose" applies unchanged in any Compose codebase.

---

### UI-7: Collect ViewModel state with `collectAsStateWithLifecycle()`, never `collectAsState()`

**Rule:** Every place a composable collects a `StateFlow` exposed by a `ViewModel`, use `collectAsStateWithLifecycle()` (from `androidx.lifecycle:lifecycle-runtime-compose`). Plain `collectAsState()` is not used in app code.

**Why:** `collectAsStateWithLifecycle` pauses collection when the composable's lifecycle drops below `STARTED` (app backgrounded) and resumes when it returns to the foreground, avoiding wasted collection and state updates while nothing is visible. `collectAsState()` has no lifecycle awareness and keeps collecting regardless of visibility.

**NIA excerpt** (`ForYouScreen.kt`, route-level composable):

```kotlin
@Composable
fun ForYouScreen(
    onTopicClick: (String) -> Unit,
    modifier: Modifier = Modifier,
    viewModel: ForYouViewModel = hiltViewModel(),
) {
    val onboardingUiState by viewModel.onboardingUiState.collectAsStateWithLifecycle()
    val feedState by viewModel.feedState.collectAsStateWithLifecycle()
    val isSyncing by viewModel.isSyncing.collectAsStateWithLifecycle()
    val deepLinkedUserNewsResource by viewModel.deepLinkedNewsResource.collectAsStateWithLifecycle()

    ForYouScreen(
        isSyncing = isSyncing,
        onboardingUiState = onboardingUiState,
        feedState = feedState,
        deepLinkedUserNewsResource = deepLinkedUserNewsResource,
        onTopicCheckedChanged = viewModel::updateTopicSelection,
        onTopicClick = onTopicClick,
        // ...remaining event callbacks forwarded to the screen-level composable
        modifier = modifier,
    )
}
```

Note the shape from UI-1/the two-layer-screens principle: the route-level `ForYouScreen` above collects state and immediately hands plain values + `viewModel::` method references to an `internal` screen-level `ForYouScreen` overload that takes no `ViewModel` parameter at all.

**Transfer note:** `collectAsStateWithLifecycle` comes from a Jetpack lifecycle artifact, independent of DI/networking stack — it applies unchanged under any backend.

> Sync note: this rule intentionally mirrors ARCH-6 in the android-architecture skill (skills load independently). If you change one, change both.

---

### UI-8: Adaptive layout (list-detail vs. single pane) is decided at the route/app level from `WindowAdaptiveInfo`, not inside a feature screen

**Rule:** Compute window size/adaptive info once, high in the navigation hierarchy (the app-level composable), and pass the resulting layout decision down — don't have individual feature screens each independently query window size and branch their own list-detail logic.

**Why:** Centralizing the adaptive decision means every feature gets consistent list-detail behavior for free through the shared navigation/scene infrastructure, instead of every screen reimplementing its own breakpoint logic and risking inconsistent thresholds across features.

**NIA excerpt** (`NiaApp.kt`, adaptive info computed at the app composable and a list-detail scene strategy applied at the navigation level):

```kotlin
@Composable
fun NiaApp(
    appState: NiaAppState,
    modifier: Modifier = Modifier,
    windowAdaptiveInfo: WindowAdaptiveInfo = currentWindowAdaptiveInfo(),
) {
    // ...

    val listDetailStrategy = rememberListDetailSceneStrategy<NavKey>()

    NavDisplay(
        entries = appState.navigationState.toEntries(entryProvider),
        sceneStrategies = listOf(listDetailStrategy),
        onBack = { navigator.goBack() },
    )
}
```

**Transfer note:** `WindowAdaptiveInfo`/`rememberListDetailSceneStrategy` are Material 3 Adaptive + Navigation 3 APIs; under a different navigation library the same principle holds — resolve the window size class once near the top of the navigation graph and pass the resulting pane decision down, rather than querying it separately inside each feature screen.

---

### UI-9: Edge-to-edge insets consumed via the `Modifier.safeDrawingPadding()` / `WindowInsets.safeDrawing` family

**Rule:** When content needs to avoid system bars (status bar, navigation bar, IME), apply insets locally with the `safeDrawing`-family APIs — `Modifier.safeDrawingPadding()`, or `WindowInsets.safeDrawing` combined with `Modifier.windowInsetsPadding(...)` / `Modifier.windowInsetsBottomHeight(...)` for a spacer — rather than disabling edge-to-edge or hardcoding padding values guessed from a status/nav bar height. Note that NIA itself only uses the `WindowInsets.safeDrawing` + `windowInsetsPadding`/`windowInsetsBottomHeight` form shown in the excerpt below — it never calls `Modifier.safeDrawingPadding()`, which exists in Compose Foundation.

**Why:** These APIs read the actual current system-bar/IME insets from the window at composition time, so the padding adapts correctly across devices, orientations, and gesture-vs-button navigation modes — a hardcoded padding value is guaranteed to be wrong on some device.

**NIA excerpt** (`ForYouScreen.kt`, a bottom spacer sized to the safe-drawing inset so the last item clears the system bar):

```kotlin
item(span = StaggeredGridItemSpan.FullLine, contentType = "bottomSpacing") {
    Column {
        Spacer(modifier = Modifier.height(8.dp))
        Spacer(Modifier.windowInsetsBottomHeight(WindowInsets.safeDrawing))
    }
}
```

For full edge-to-edge migration work, use the dedicated `edge-to-edge` skill if installed — do not improvise.

---

## Sources

- `feature/foryou/impl/src/main/kotlin/.../ForYouScreen.kt`
- `core/ui/src/main/kotlin/.../NewsFeed.kt`
- `app/src/main/kotlin/.../ui/NiaApp.kt`
