# Coroutines and Flow

Rules for dispatcher injection, application-level coroutine scope, and cold-vs-hot `Flow` usage. Source: Now in Android (NIA) `core/common` module.

### KT-1: Dispatchers are injected via a qualifier annotation, never hardcoded

**Rule:** Never reference `Dispatchers.IO` or `Dispatchers.Default` directly inside a class that does work off the main thread. Define a `@Qualifier` annotation parameterized by an enum of dispatcher kinds, and inject a `CoroutineDispatcher` through the constructor using that qualifier.

**Why:** A hardcoded `Dispatchers.IO` reference can't be swapped for a `TestDispatcher` in unit tests, so any coroutine launched on it runs on a real background thread during tests — non-deterministic and slow. Injecting the dispatcher means production code gets the real dispatcher and tests supply a synchronous one, with zero changes to the class under test.

**NIA excerpt** (`NiaDispatchers.kt`, full file):

```kotlin
package com.google.samples.apps.nowinandroid.core.common.network

import javax.inject.Qualifier
import kotlin.annotation.AnnotationRetention.RUNTIME

@Qualifier
@Retention(RUNTIME)
annotation class Dispatcher(val niaDispatcher: NiaDispatchers)

enum class NiaDispatchers {
    Default,
    IO,
}
```

**NIA excerpt** (`DispatchersModule.kt`, provides the two dispatchers):

```kotlin
@Module
@InstallIn(SingletonComponent::class)
object DispatchersModule {
    @Provides
    @Dispatcher(IO)
    fun providesIODispatcher(): CoroutineDispatcher = Dispatchers.IO

    @Provides
    @Dispatcher(Default)
    fun providesDefaultDispatcher(): CoroutineDispatcher = Dispatchers.Default
}
```

A class then requests a dispatcher by annotating the constructor parameter: `@Dispatcher(IO) private val ioDispatcher: CoroutineDispatcher`.

**Testability:** because the dispatcher arrives through the constructor, a test can pass a `StandardTestDispatcher`/`UnconfinedTestDispatcher` directly — no need for `Dispatchers.setMain()` tricks except for `viewModelScope`'s built-in `Dispatchers.Main` usage, which is what a `MainDispatcherRule` (see the testing skill) exists to swap.

**Transfer note:** Under Koin, the same shape is a qualified `single`/`factory`: `single<CoroutineDispatcher>(named("IO")) { Dispatchers.IO }`, injected with `get(named("IO"))`. The qualifier-over-hardcoded-reference principle is identical regardless of DI framework.

---

### KT-2: Application-level coroutine work uses an injected `@ApplicationScope`, never `GlobalScope`

**Rule:** For coroutine work that must outlive the caller (e.g. a repository write that should complete even if the screen that triggered it navigates away), inject a qualified `CoroutineScope` built once and shared as a singleton. Never launch that work on `GlobalScope`.

**Why:** `GlobalScope` is untethered from the app's lifecycle and untestable — code launched on it can't be cancelled together with the rest of the app, and tests have no way to await or intercept its coroutines. An injected `@ApplicationScope`, backed by a `SupervisorJob` so one failing child doesn't cancel its siblings, gives the same "survive the caller" behavior while staying swappable and cancellable as a unit.

**NIA excerpt** (`CoroutineScopesModule.kt`):

```kotlin
@Retention(AnnotationRetention.RUNTIME)
@Qualifier
annotation class ApplicationScope

@Module
@InstallIn(SingletonComponent::class)
internal object CoroutineScopesModule {
    @Provides
    @Singleton
    @ApplicationScope
    fun providesCoroutineScope(
        @Dispatcher(Default) dispatcher: CoroutineDispatcher,
    ): CoroutineScope = CoroutineScope(SupervisorJob() + dispatcher)
}
```

**Transfer note:** Under Koin: `single<CoroutineScope>(named("ApplicationScope")) { CoroutineScope(SupervisorJob() + get(named("Default"))) }`. The `SupervisorJob()` + shared singleton pattern is plain kotlinx.coroutines, independent of the DI framework.

---

### KT-3: `flowOn` belongs in the data layer, close to the dispatcher-bound work

**Rule:** Apply `.flowOn(dispatcher)` at the point in the data layer where the upstream work actually needs a specific dispatcher (e.g. wrapping a blocking disk/network call), not in the ViewModel or UI layer.

**Why:** `flowOn` changes the dispatcher for everything *upstream* of it in the operator chain, not downstream — placing it far from the dispatcher-bound work makes the affected code hard to spot and easy to place incorrectly, while placing it right next to the blocking call keeps the performance-sensitive boundary visible and correct.

```kotlin
// data layer — flowOn wraps the blocking/IO-bound work directly
fun getRecentSearches(): Flow<List<String>> = searchDao.getRecentSearches()
    .map { it.toDomainModel() }
    .flowOn(ioDispatcher)

// ViewModel — no flowOn here; it just collects the already-scheduled stream
val recentSearches: StateFlow<List<String>> =
    recentSearchRepository.getRecentSearches()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
```

---

### KT-4: Repositories expose cold `Flow`s; only a state holder converts to hot state with `stateIn`

**Rule:** A repository or data source returns a cold `Flow` — it does no work until collected, and starts fresh for every collector. Converting that cold stream into a shared, hot `StateFlow` with `stateIn` happens only in a state holder (a ViewModel, or an equivalent `viewModelScope`-scoped class), never inside the repository itself.

**Why:** Keeping repositories cold means every collector gets an independent, up-to-date stream and the repository itself doesn't need to reason about *when* to start or stop doing work — that lifecycle decision belongs to whoever owns a `CoroutineScope` with a real lifecycle (the ViewModel's `viewModelScope`). A repository that calls `stateIn` internally would force a specific sharing policy and scope onto every consumer, including tests.

```kotlin
// data layer — cold Flow, no stateIn
interface RecentSearchRepository {
    fun getRecentSearches(): Flow<List<String>>
}

// ViewModel — the only place stateIn happens
val recentSearches: StateFlow<List<String>> =
    recentSearchRepository.getRecentSearches()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
```

**Transfer note:** Cold-repository / hot-only-in-state-holder is plain kotlinx.coroutines semantics — it holds unchanged whether the repository is backed by Room/Retrofit or SQLDelight/Ktor.

---

## Sources

- `core/common/src/main/kotlin/.../network/NiaDispatchers.kt`
- `core/common/src/main/kotlin/.../network/di/DispatchersModule.kt`
- `core/common/src/main/kotlin/.../network/di/CoroutineScopesModule.kt`
