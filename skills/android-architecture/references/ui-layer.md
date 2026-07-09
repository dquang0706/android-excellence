# UI Layer

Rules for ViewModels, screen state, and the Compose side of the UI layer. Source: Now in Android (NIA) `feature/foryou` module.

### ARCH-1: Sealed interface `UiState` per screen

**Rule:** Model every screen's state as a `sealed interface` (or `sealed class`) with one variant per distinct rendering case (loading, loaded, failed, empty). Never use a single mutable data class with nullable/boolean flags to fake these states.

**Why:** A sealed hierarchy makes illegal states unrepresentable — the compiler forces exhaustive `when` handling in the composable, so a new state can't be silently ignored, and the UI can't render "loading" and "loaded" data at the same time.

**NIA excerpt** (`OnboardingUiState.kt`):

```kotlin
sealed interface OnboardingUiState {
    data object Loading : OnboardingUiState
    data object LoadFailed : OnboardingUiState
    data object NotShown : OnboardingUiState

    data class Shown(
        val topics: List<FollowableTopic>,
    ) : OnboardingUiState {
        val isDismissable: Boolean get() = topics.any { it.isFollowed }
    }
}
```

**Transfer note:** Framework-agnostic — the same sealed-interface shape works identically whether the underlying stack is Hilt/Retrofit or Koin/Ktor; only the data feeding the state changes.

---

### ARCH-2: One `StateFlow<UiState>` built with `stateIn(WhileSubscribed(5_000))`

**Rule:** Expose exactly one `StateFlow<UiState>` per screen (or per independent region of a screen) from the ViewModel, built by collecting upstream `Flow`s and converting with `.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initialValue)`.

**Why:** `stateIn` turns a cold, repository-sourced `Flow` into a hot, lifecycle-aware `StateFlow` that survives configuration changes (the underlying flow isn't restarted on rotation) while still unsubscribing from upstream work shortly after the UI goes to the background. The 5-second timeout is a deliberate buffer: it's long enough to survive a configuration change (which briefly stops and restarts collection) but short enough to release resources when the user genuinely navigates away.

**NIA excerpt** (`ForYouViewModel.kt`):

```kotlin
val feedState: StateFlow<NewsFeedUiState> =
    userNewsResourceRepository.observeAllForFollowedTopics()
        .map(NewsFeedUiState::Success)
        .stateIn(
            scope = viewModelScope,
            started = SharingStarted.WhileSubscribed(5_000),
            initialValue = NewsFeedUiState.Loading,
        )

val onboardingUiState: StateFlow<OnboardingUiState> =
    combine(
        shouldShowOnboarding,
        getFollowableTopics(),
    ) { shouldShowOnboarding, topics ->
        if (shouldShowOnboarding) OnboardingUiState.Shown(topics = topics)
        else OnboardingUiState.NotShown
    }.stateIn(
        scope = viewModelScope,
        started = SharingStarted.WhileSubscribed(5_000),
        initialValue = OnboardingUiState.Loading,
    )
```

**Transfer note:** `combine` + `stateIn` is pure Kotlin coroutines — it applies unchanged regardless of DI framework or network client; only the sources being combined (repositories) change.

---

### ARCH-3: No Android framework classes in ViewModels, except `SavedStateHandle`

**Rule:** A ViewModel's constructor and body must not reference `Context`, `Activity`, `Fragment`, `View`, or other Android UI-framework classes. The one sanctioned exception is `SavedStateHandle`, which is part of the ViewModel/lifecycle contract itself.

**Why:** ViewModels outlive individual `Activity`/`Fragment` instances (they survive configuration changes) and must be unit-testable off-device. Holding a `Context` or `View` risks leaking a destroyed UI instance and makes the ViewModel untestable without an Android runtime.

**NIA excerpt** (`ForYouViewModel.kt` constructor):

```kotlin
@HiltViewModel
class ForYouViewModel @Inject constructor(
    private val savedStateHandle: SavedStateHandle,
    syncManager: SyncManager,
    private val analyticsHelper: AnalyticsHelper,
    private val userDataRepository: UserDataRepository,
    userNewsResourceRepository: UserNewsResourceRepository,
    getFollowableTopics: GetFollowableTopicsUseCase,
) : ViewModel()
```

Every dependency is a repository, use case, or plain helper interface — no `Context`, no `View`.

**Transfer note:** Applies identically under Koin (`viewModel { ForYouViewModel(get(), get(), ...) }`) — the constructor shape doesn't change, only how it's provided.

---

### ARCH-4: Navigation args flow in through `SavedStateHandle`

**Rule:** Read navigation arguments (deep-link IDs, route params) from the injected `SavedStateHandle`, exposed as a `Flow`/`StateFlow`, rather than passing them as plain constructor parameters or reading them from a `NavBackStackEntry` inside the ViewModel.

**Why:** `SavedStateHandle` survives process death and configuration changes, and keeps the ViewModel decoupled from the navigation library's back-stack objects — the ViewModel only depends on a key/value bundle contract.

**NIA excerpt** (`ForYouViewModel.kt`):

```kotlin
val deepLinkedNewsResource = savedStateHandle.getStateFlow<String?>(
    key = DEEP_LINK_NEWS_RESOURCE_ID_KEY,
    null,
)
    .flatMapLatest { newsResourceId ->
        if (newsResourceId == null) {
            flowOf(emptyList())
        } else {
            userNewsResourceRepository.observeAll(
                NewsResourceQuery(filterNewsIds = setOf(newsResourceId)),
            )
        }
    }
    .map { it.firstOrNull() }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), null)
```

**Transfer note:** `SavedStateHandle` is a Jetpack lifecycle API, independent of DI framework or networking stack — no change needed under Koin/Ktor.

---

### ARCH-5: Events are ViewModel functions, not exposed mutable state

**Rule:** User actions call plain functions on the ViewModel (`fun updateTopicSelection(...)`, `fun dismissOnboarding()`); the ViewModel never exposes a mutable `MutableStateFlow` or `var` for the UI to write to directly.

**Why:** This is the "events flow down" half of UDF. If the UI could mutate ViewModel state directly, state changes could originate from multiple places (UI *and* ViewModel), breaking the single-source-of-truth guarantee `StateFlow` is meant to provide.

**NIA excerpt** (`ForYouViewModel.kt`):

```kotlin
fun updateTopicSelection(topicId: String, isChecked: Boolean) {
    viewModelScope.launch {
        userDataRepository.setTopicIdFollowed(topicId, isChecked)
    }
}

fun updateNewsResourceSaved(newsResourceId: String, isChecked: Boolean) {
    viewModelScope.launch {
        userDataRepository.setNewsResourceBookmarked(newsResourceId, isChecked)
    }
}

fun dismissOnboarding() {
    viewModelScope.launch {
        userDataRepository.setShouldHideOnboarding(true)
    }
}
```

Each function launches a coroutine that writes through a repository; the resulting `StateFlow` updates automatically because it's derived from that same repository's stream.

**Transfer note:** Same shape with any repository implementation — swapping Retrofit/Room for Ktor/SQLDelight doesn't change the "function in, stream out" event contract.

---

### ARCH-6: Collect state with `collectAsStateWithLifecycle` in Compose

**Rule:** On the Compose side, collect the ViewModel's `StateFlow` using `collectAsStateWithLifecycle()`, not the plain `collectAsState()`.

**Why:** `collectAsStateWithLifecycle` stops collecting when the composable's lifecycle drops below `STARTED` (e.g. app backgrounded) and resumes when it comes back, avoiding wasted work and unnecessary state updates while the UI isn't visible — `collectAsState()` has no such lifecycle awareness and keeps collecting regardless.

**NIA excerpt** (`ForYouScreen.kt`, shortened):

```kotlin
@Composable
fun ForYouScreen(
    onTopicClick: (String) -> Unit,
    modifier: Modifier = Modifier,
    viewModel: ForYouViewModel = hiltViewModel(),
) {
    val onboardingUiState by viewModel.onboardingUiState.collectAsStateWithLifecycle()
    val feedState by viewModel.feedState.collectAsStateWithLifecycle()
    ForYouScreen(
        onboardingUiState = onboardingUiState,
        feedState = feedState,
        onTopicCheckedChanged = viewModel::updateTopicSelection,
        // ...isSyncing, deep-link state, and remaining viewModel:: event callbacks
    )
}
```

**Transfer note:** `collectAsStateWithLifecycle` comes from `androidx.lifecycle:lifecycle-runtime-compose` — it is unrelated to DI/networking choices and applies unchanged under any backend stack.

> Sync note: this rule intentionally mirrors UI-7 in the android-compose skill (skills load independently). If you change one, change both.
