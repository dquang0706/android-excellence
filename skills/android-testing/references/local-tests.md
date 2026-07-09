# Local (JVM) Tests

Rules for fakes, ViewModel unit tests, and Flow assertions. Source: Now in Android (NIA) `core/testing` and `feature/foryou` modules.

The stack: **kotlinx-coroutines-test** (`runTest`, `TestDispatcher`) for running suspend code deterministically, **Turbine** for asserting complex/multi-emission Flow sequences, **Truth** for readable assertions (`assertThat(x).isEqualTo(y)`). Plain `kotlin.test` assertions (`assertEquals`) are also used in NIA and are fine for simple single-value checks.

### TEST-1: Fakes implement the real interface, backed by a hot in-memory Flow

**Rule:** A `Test*` fake repository implements the production interface directly. Reads are exposed as a `Flow` sourced from a private `MutableSharedFlow` (or `MutableStateFlow`); writes call `tryEmit` with a copy of the current value. Expose one small test-only setter (e.g. `setUserData(...)`) so tests can push arbitrary state directly, bypassing the normal write methods.

**Why:** Because the fake implements the real interface, the system under test (a ViewModel, a use case) cannot tell it apart from the production repository — no special test-only branch is needed in production code. Backing it with a hot `MutableSharedFlow` (rather than a `List` you fetch synchronously) means the fake behaves like a real reactive data source: collectors observe updates as they happen, exactly like they would against Room or DataStore.

**NIA excerpt** (`TestUserDataRepository.kt`, shortened):

```kotlin
class TestUserDataRepository : UserDataRepository {
    private val _userData =
        MutableSharedFlow<UserData>(replay = 1, onBufferOverflow = DROP_OLDEST)

    private val currentUserData get() = _userData.replayCache.firstOrNull() ?: emptyUserData

    override val userData: Flow<UserData> = _userData.filterNotNull()

    override suspend fun setTopicIdFollowed(followedTopicId: String, followed: Boolean) {
        currentUserData.let { current ->
            val followedTopics = if (followed) {
                current.followedTopics + followedTopicId
            } else {
                current.followedTopics - followedTopicId
            }
            _userData.tryEmit(current.copy(followedTopics = followedTopics))
        }
    }

    /** A test-only API to allow setting of user data directly. */
    fun setUserData(userData: UserData) {
        _userData.tryEmit(userData)
    }
}
```

**Transfer note:** The pattern — implement the real interface, back reads with a hot `Flow`, add one test-only bulk setter — is pure Kotlin coroutines and applies unchanged under any DI framework or backend stack.

---

### TEST-2: `MainDispatcherRule` swaps `Dispatchers.Main` for a `TestDispatcher`

**Rule:** Every test class that exercises a `ViewModel` (or anything launching on `Dispatchers.Main`) applies a JUnit `TestRule` that calls `Dispatchers.setMain(testDispatcher)` before each test and `Dispatchers.resetMain()` after.

**Why:** `viewModelScope` launches coroutines on `Dispatchers.Main`, which doesn't exist on the JVM test runtime (no Android `Looper`). Without swapping it for a `TestDispatcher`, `viewModelScope.launch { ... }` throws immediately. The rule also ensures the swap is cleaned up after every test so dispatcher state doesn't leak between tests.

**NIA excerpt** (`MainDispatcherRule.kt`, full):

```kotlin
class MainDispatcherRule(
    private val testDispatcher: TestDispatcher = UnconfinedTestDispatcher(),
) : TestWatcher() {
    override fun starting(description: Description) = Dispatchers.setMain(testDispatcher)

    override fun finished(description: Description) = Dispatchers.resetMain()
}
```

Applied in a test class with `@get:Rule val mainDispatcherRule = MainDispatcherRule()`.

**Transfer note:** `Dispatchers.setMain`/`resetMain` are part of `kotlinx-coroutines-test` and are framework-agnostic — this rule applies to any ViewModel-equivalent state holder built on coroutines, regardless of DI or UI framework.

---

### TEST-3: ViewModel tests wire real ViewModel + fakes, then assert on state

**Rule:** In `setup()` (or the test constructor), build every fake repository/use case, then construct the *real* ViewModel class with those fakes injected. Each test then pushes data into the fakes and asserts on the ViewModel's exposed `StateFlow` value — never on the fakes' internal call history.

**Why:** This exercises the ViewModel's actual `combine`/`stateIn`/`map` wiring end-to-end, the same code path that runs in production, while keeping the test fast and hermetic (no Android runtime, no network). Asserting on `StateFlow.value` (or a collected emission) checks the behavior a screen would actually observe, not an implementation detail like which repository method fired.

**NIA excerpt** (`ForYouViewModelTest.kt`, shortened to one scenario):

```kotlin
class ForYouViewModelTest {
    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val userDataRepository = TestUserDataRepository()
    private val topicsRepository = TestTopicsRepository()
    private val newsRepository = TestNewsRepository()
    private val userNewsResourceRepository = CompositeUserNewsResourceRepository(
        newsRepository = newsRepository,
        userDataRepository = userDataRepository,
    )
    private lateinit var viewModel: ForYouViewModel

    @Before
    fun setup() {
        viewModel = ForYouViewModel(
            savedStateHandle = SavedStateHandle(),
            syncManager = TestSyncManager(),
            analyticsHelper = TestAnalyticsHelper(),
            userDataRepository = userDataRepository,
            userNewsResourceRepository = userNewsResourceRepository,
            getFollowableTopics = GetFollowableTopicsUseCase(topicsRepository, userDataRepository),
        )
    }

    @Test
    fun stateIsInitiallyLoading() = runTest {
        assertEquals(OnboardingUiState.Loading, viewModel.onboardingUiState.value)
        assertEquals(NewsFeedUiState.Loading, viewModel.feedState.value)
    }

    @Test
    fun onboardingIsShownWhenNewsResourcesAreLoading() = runTest {
        backgroundScope.launch(UnconfinedTestDispatcher()) { viewModel.onboardingUiState.collect() }
        backgroundScope.launch(UnconfinedTestDispatcher()) { viewModel.feedState.collect() }

        topicsRepository.sendTopics(sampleTopics)
        userDataRepository.setFollowedTopicIds(emptySet())

        assertEquals(
            OnboardingUiState.Shown(topics = sampleTopics.map { FollowableTopic(it, false) }),
            viewModel.onboardingUiState.value,
        )
    }
}
```

Note the `backgroundScope.launch(UnconfinedTestDispatcher()) { collect() }` idiom: it starts collecting a `stateIn`-backed `StateFlow` so its upstream `combine`/`map` chain actually runs, without blocking the test — `runTest`'s `backgroundScope` is cancelled automatically at the end of the test.

**Transfer note:** "Real ViewModel + fakes + a Main dispatcher swap" is a coroutines/architecture pattern independent of DI framework — it applies unchanged whether the ViewModel is provided by Hilt, Koin, or manual construction.

---

### TEST-4: Use Turbine's `test { }` for multi-emission Flow assertions

**Rule:** When a test needs to assert an ordered sequence of emissions from a `Flow` (not just one terminal value), collect it with Turbine's `flow.test { awaitItem(); awaitItem(); ...; awaitComplete() }` instead of manually collecting into a list or racing `first()`/`toList()`.

**Why:** Turbine drives the flow inside `runTest`'s virtual time and fails fast with a clear message if an expected item never arrives, an unexpected item arrives, or the flow doesn't complete/cancel when expected — hand-rolled collection loops either hang or silently miss timing bugs.

**NIA excerpt** (`ResultKtTest.kt`, `core/common`):

```kotlin
@Test
fun Result_catches_errors() = runTest {
    flow {
        emit(1)
        throw Exception("Test Done")
    }
        .asResult()
        .test {
            assertEquals(Result.Loading, awaitItem())
            assertEquals(Result.Success(1), awaitItem())

            when (val errorResult = awaitItem()) {
                is Result.Error -> assertEquals("Test Done", errorResult.exception.message)
                Result.Loading, is Result.Success ->
                    throw IllegalStateException("The flow should have emitted an Error Result")
            }

            awaitComplete()
        }
}
```

For a single expected value, a plain `viewModel.uiState.first()` (or reading `.value` after collecting in `backgroundScope`, as in TEST-3) is simpler and just as correct — reach for Turbine when the sequence itself (order, count, completion) is what's under test.

**Transfer note:** Turbine is a general-purpose Flow-testing library with no ties to Android, Hilt, or any networking stack — it works identically testing a repository Flow, a ViewModel Flow, or a plain use case Flow.

---

### TEST-5: Truth for readable assertions

**Rule:** Prefer Truth's `assertThat(actual).isEqualTo(expected)` / `.containsExactly(...).inOrder()` style over raw JUnit `assertEquals` for anything beyond a trivial single value — especially collections, where Truth's failure output shows exactly what differed.

**Why:** `containsExactly(...).inOrder()` fails with a diff showing the actual vs. expected list contents; the equivalent hand-rolled `assertEquals(listOf(...), actual)` failure just prints two flat `toString()`s, which is much slower to debug for anything with more than two or three elements.

**NIA excerpt** (`NavigatorTest.kt`, `core/navigation`):

```kotlin
@Test
fun testNavigateSingleTop() {
    navigator.navigate(TestKeyFirst)

    assertThat(navigationState.currentSubStack).containsExactly(
        TestFirstTopLevelKey,
        TestKeyFirst,
    ).inOrder()
}
```

**Transfer note:** Same fakes-plus-assertion-library philosophy carries over unchanged under kotest/JUnit5 — swap `runTest`/Turbine/Truth for kotest's `runTest` equivalent, `Flow.test { }` (kotest also ships a Turbine-like API), and kotest matchers (`actual shouldBe expected`); the fakes themselves don't change at all.

---

## Sources

- `core/testing/src/main/kotlin/.../repository/TestUserDataRepository.kt`
- `core/testing/src/main/kotlin/.../util/MainDispatcherRule.kt`
- `feature/foryou/impl/src/test/kotlin/.../ForYouViewModelTest.kt`
- `core/common/src/test/kotlin/.../result/ResultKtTest.kt`
- `core/navigation/src/test/kotlin/.../NavigatorTest.kt`
- `AGENTS.md` (local test stack: kotlinx.coroutines, Turbine, Truth)
