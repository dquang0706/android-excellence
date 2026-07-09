# Naming and Idioms

Rules for interface/implementation naming, `Result<T>`-based error handling, and general Kotlin idioms (immutability, null-safety, sealed modeling). Source: Now in Android (NIA) `core/common`, `core/data`, `core/network`, `core/data-test`, `core/testing` modules.

### KT-8: Interface name is a clean noun; implementation prefix states the strategy

**Rule:** Name an interface after the thing it models, with no `I` prefix and no suffix (`NewsRepository`, `NiaNetworkDataSource`). Name each implementation with a prefix that states *how* it fulfills the interface, never a generic `Impl` suffix.

**Why:** `NewsRepositoryImpl` tells a reader nothing beyond "this is the implementation" — if a second implementation ever appears (a fake for tests, a demo build variant), `Impl` can't be reused and gives no hint which one to reach for. A strategy prefix answers "which one, and why" at the call site and in the DI module: `OfflineFirst*` is backed by a local store that syncs from network, `Retrofit*` talks to a real HTTP API, `Demo*` returns canned data for the demo build flavor, `Fake*`/`Test*` are in-memory doubles for tests.

| Interface | Implementation | Strategy prefix means |
|---|---|---|
| `NewsRepository` | `OfflineFirstNewsRepository` | local DB is source of truth, synced from network |
| `RecentSearchRepository` | `DefaultRecentSearchRepository` | the one obvious implementation — no competing strategy exists |
| `NiaNetworkDataSource` | `RetrofitNiaNetwork` | backed by Retrofit over real HTTP |
| `NiaNetworkDataSource` | `DemoNiaNetworkDataSource` | returns canned/bundled data for the demo build flavor |
| `UserDataRepository` | `FakeUserDataRepository` | in-memory, Hilt-injectable double for the demo flavor / instrumented tests |
| `UserDataRepository` | `TestUserDataRepository` | in-memory double built for fast local unit tests (no Hilt) |

Note the last two rows: `NewsRepository`/`UserDataRepository`/`NiaNetworkDataSource` each have exactly one *production* implementation bound via `@Binds`, plus separate `Fake*`/`Test*` doubles that live in test-only modules (`core/data-test`, `core/testing`) and are never bound into the production graph.

**Transfer note:** The prefix vocabulary (`OfflineFirst*`, `Default*`, `Retrofit*`, `Demo*`, `Fake*`, `Test*`) is a project convention, not tied to Hilt or Retrofit — swapping to Koin/Ktor would rename `Retrofit*` to something like `Ktor*`, but the "prefix states the strategy" rule and the rest of the vocabulary carry over unchanged.

---

### KT-9: Fallible/loading async work is a sealed `Result<T>`, produced by `Flow<T>.asResult()`

**Rule:** Represent the outcome of an async operation that can succeed, fail, or still be loading as the sealed interface `Result<out T>`, with variants `Loading`, `Success(data)`, and `Error(exception)` — copied exactly as NIA defines them, no additions. Produce it from an existing `Flow<T>` with the `asResult()` extension rather than hand-writing the `map`/`onStart`/`catch` chain at each call site.

**Why:** A sealed `Result` makes all three outcomes explicit in the type system, so a collector's `when` block must handle loading and error alongside success — a plain `try/catch` around collection can't represent "still loading," and a nullable return type can't distinguish "no data yet" from "failed."

**NIA excerpt** (`Result.kt`, full file):

```kotlin
sealed interface Result<out T> {
    data class Success<T>(val data: T) : Result<T>
    data class Error(val exception: Throwable) : Result<Nothing>
    data object Loading : Result<Nothing>
}

fun <T> Flow<T>.asResult(): Flow<Result<T>> = map<T, Result<T>> { Result.Success(it) }
    .onStart { emit(Result.Loading) }
    .catch { emit(Result.Error(it)) }
```

Collecting side (typical ViewModel usage):

```kotlin
val uiState: StateFlow<NewsUiState> = newsRepository.getNews()
    .asResult()
    .map { result ->
        when (result) {
            is Result.Loading -> NewsUiState.Loading
            is Result.Success -> NewsUiState.Success(result.data)
            is Result.Error -> NewsUiState.Error(result.exception)
        }
    }
    .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), NewsUiState.Loading)
```

**Transfer note:** `Result<T>` plus `asResult()` is pure kotlinx.coroutines — no Hilt/Retrofit dependency, applies unchanged under any DI/networking stack.

---

### KT-10: `val` and immutable collection types by default

**Rule:** Declare properties and locals with `val` unless reassignment is a genuine, local requirement. Expose collection-typed properties as the read-only `List`/`Set`/`Map` interfaces, not `MutableList`/`MutableSet`/`MutableMap`, especially across a class boundary.

**Why:** A `val` and a read-only collection type close off an entire category of bugs at compile time — nothing outside the declaring scope can reassign or mutate the reference, so reasoning about a class's state doesn't require checking every caller for accidental mutation.

```kotlin
// Avoid
class SearchResults {
    var items: MutableList<String> = mutableListOf()
}

// Prefer
class SearchResults {
    val items: List<String> = emptyList()
}
```

---

### KT-11: `!!` is forbidden — use `?:` with a fallback, or `checkNotNull` with a message

**Rule:** Never use the not-null assertion operator `!!`. When a nullable value must be non-null to proceed, either provide a real fallback with the Elvis operator `?:`, or fail loudly with `checkNotNull(value) { "message explaining why this should never be null" }`.

**Why:** `!!` throws a bare `NullPointerException` with no message and no context about which value was null or why it mattered — `checkNotNull` throws with an explicit message that tells the next debugger exactly what invariant broke, and `?:` avoids throwing at all when a sensible default exists.

```kotlin
// Avoid
val topicId = savedStateHandle.get<String>("topicId")!!

// Prefer — real fallback exists
val topicId = savedStateHandle.get<String>("topicId") ?: return

// Prefer — no sensible fallback, fail with context instead
val topicId = checkNotNull(savedStateHandle.get<String>("topicId")) {
    "topicId is required in ForYouRoute navigation args"
}
```

---

### KT-12: Model a closed set of states as a `sealed interface`, not an enum with flags

**Rule:** When a value represents one of a fixed set of mutually exclusive states — especially when different states carry different data — model it as a `sealed interface`/`sealed class` with one variant per state. Do not model it as an `enum class` plus separate nullable fields or boolean flags bolted onto a shared data class.

**Why:** An enum-plus-flags shape allows illegal combinations to exist at runtime (e.g. a "loading" enum value next to a non-null `data` field that shouldn't be there yet). A sealed hierarchy makes each state carry exactly the data it needs and forces exhaustive `when` handling at every call site, so the compiler rejects illegal combinations and flags unhandled new states.

```kotlin
// Avoid — illegal states representable (status = LOADING but data != null?)
data class SearchUiState(
    val status: Status, // enum: LOADING, SUCCESS, ERROR
    val data: List<String>? = null,
    val error: Throwable? = null,
)

// Prefer — each state carries only the data it needs
sealed interface SearchUiState {
    data object Loading : SearchUiState
    data class Success(val data: List<String>) : SearchUiState
    data class Error(val exception: Throwable) : SearchUiState
}
```

---

## Sources

- `core/common/src/main/kotlin/.../result/Result.kt`
- `core/data/src/main/kotlin/.../di/DataModule.kt`
- `core/data/src/main/kotlin/.../repository/OfflineFirstNewsRepository.kt`
- `core/data/src/main/kotlin/.../repository/DefaultRecentSearchRepository.kt`
- `core/network/src/main/kotlin/.../retrofit/RetrofitNiaNetwork.kt`
- `core/network/src/main/kotlin/.../demo/DemoNiaNetworkDataSource.kt`
- `core/data-test/src/main/kotlin/.../repository/FakeUserDataRepository.kt`
- `core/testing/src/main/kotlin/.../repository/TestUserDataRepository.kt`
