# Data Layer

Rules for repositories, offline-first storage, background sync, and preferences. Source: Now in Android (NIA) `core/data` and `sync/work` modules.

### ARCH-7: Repository interface lives in the data layer, exposed as streams

**Rule:** Declare a repository as an `interface` in the data layer, with query methods returning `Flow<T>` rather than one-shot `suspend fun` calls. Callers (ViewModels or use cases) depend on the interface, not the implementation.

**Why:** Returning `Flow` lets the repository push updates whenever the underlying local store changes, so the UI stays live without polling. Depending on the interface (not the impl) keeps the data layer swappable and testable behind a fake.

**NIA excerpt** (`NewsRepository.kt`):

```kotlin
interface NewsRepository : Syncable {
    fun getNewsResources(
        query: NewsResourceQuery = NewsResourceQuery(
            filterTopicIds = null,
            filterNewsIds = null,
        ),
    ): Flow<List<NewsResource>>
}
```

**Transfer note:** The interface-plus-`Flow` shape is plain Kotlin; it applies whether the implementation talks to Room + Retrofit or, e.g., SQLDelight + Ktor.

---

### ARCH-8: Offline-first implementations are named `OfflineFirst*`

**Rule:** Name the concrete offline-first implementation class `OfflineFirst<Entity>Repository` (e.g. `OfflineFirstNewsRepository`), and keep it `internal` so only the interface is visible outside the module.

**Why:** The naming makes the offline-first contract explicit at the call site and in code review — a reader immediately knows reads come from local storage, not network. Marking it `internal` prevents other modules from depending on implementation details and forces them through the interface.

**NIA excerpt** (`OfflineFirstNewsRepository.kt`):

```kotlin
/**
 * Disk storage backed implementation of the [NewsRepository].
 * Reads are exclusively from local storage to support offline access.
 */
internal class OfflineFirstNewsRepository @Inject constructor(
    private val niaPreferencesDataSource: NiaPreferencesDataSource,
    private val newsResourceDao: NewsResourceDao,
    private val topicDao: TopicDao,
    private val network: NiaNetworkDataSource,
    private val notifier: Notifier,
) : NewsRepository {

    override fun getNewsResources(
        query: NewsResourceQuery,
    ): Flow<List<NewsResource>> = newsResourceDao.getNewsResources(
        useFilterTopicIds = query.filterTopicIds != null,
        filterTopicIds = query.filterTopicIds ?: emptySet(),
        useFilterNewsIds = query.filterNewsIds != null,
        filterNewsIds = query.filterNewsIds ?: emptySet(),
    ).map { it.map(PopulatedNewsResource::asExternalModel) }
}
```

Note `getNewsResources` reads only from `newsResourceDao` (Room) — the `network` dependency is used exclusively inside `syncWith`, never inside a read method.

**Transfer note:** The `internal` + `OfflineFirst*` naming convention transfers directly; swap Room/Retrofit for SQLDelight/Ktor and the class still reads only from local storage in its public read methods.

---

### ARCH-9: Room (or equivalent local store) is the source of truth

**Rule:** All UI-facing read methods query the local database exclusively. The network client is never called from a method the UI reads from directly — it is only invoked from sync code.

**Why:** This is what makes the app usable offline and keeps read latency consistent (no waiting on network) — the trade-off is that data can be briefly stale until the next sync, which offline-first apps treat as acceptable.

**NIA excerpt:** see ARCH-8 — `getNewsResources` above never touches `network`; only `syncWith` (ARCH-10) does.

**Transfer note:** Applies with any local persistence layer (Room, SQLDelight, Realm) — the constraint is architectural (reads never hit network), not tied to a specific database library.

---

### ARCH-10: `Synchronizer` / `changeListSync` pattern drives sync logic

**Rule:** Implement sync as a `suspend fun syncWith(synchronizer: Synchronizer): Boolean` on the repository (via a `Syncable` interface), delegating the actual diffing to a shared `changeListSync` helper that reads the last synced version, fetches only what changed, and updates the stored version on success.

**Why:** Centralizing the "diff since last version, fetch, upsert, delete, bump version" logic in one reusable function keeps every repository's sync implementation small and consistent, and guarantees version bookkeeping isn't forgotten or duplicated per-repository.

**NIA excerpt** (`OfflineFirstNewsRepository.kt`, shortened):

```kotlin
override suspend fun syncWith(synchronizer: Synchronizer): Boolean {
    var isFirstSync = false
    return synchronizer.changeListSync(
        versionReader = ChangeListVersions::newsResourceVersion,
        changeListFetcher = { currentVersion ->
            isFirstSync = currentVersion <= 0
            network.getNewsResourceChangeList(after = currentVersion)
        },
        versionUpdater = { latestVersion -> copy(newsResourceVersion = latestVersion) },
        modelDeleter = newsResourceDao::deleteNewsResources,
        modelUpdater = { changedIds ->
            changedIds.chunked(SYNC_BATCH_SIZE).forEach { chunkedIds ->
                val networkNewsResources = network.getNewsResources(ids = chunkedIds)
                newsResourceDao.upsertNewsResources(
                    newsResourceEntities = networkNewsResources.map(NetworkNewsResource::asEntity),
                )
            }
        },
    )
}
```

`changeListSync` itself (`SyncUtilities.kt`, shortened):

```kotlin
suspend fun Synchronizer.changeListSync(
    versionReader: (ChangeListVersions) -> Int,
    changeListFetcher: suspend (Int) -> List<NetworkChangeList>,
    versionUpdater: ChangeListVersions.(Int) -> ChangeListVersions,
    modelDeleter: suspend (List<String>) -> Unit,
    modelUpdater: suspend (List<String>) -> Unit,
) = suspendRunCatching {
    val currentVersion = versionReader(getChangeListVersions())
    val changeList = changeListFetcher(currentVersion)
    if (changeList.isEmpty()) return@suspendRunCatching true
    val (deleted, updated) = changeList.partition(NetworkChangeList::isDelete)
    modelDeleter(deleted.map(NetworkChangeList::id))
    modelUpdater(updated.map(NetworkChangeList::id))
    updateChangeListVersions { versionUpdater(changeList.last().changeListVersion) }
}.isSuccess
```

Background trigger — a `CoroutineWorker` implementing `Synchronizer` runs the repositories' `sync()` in parallel (`SyncWorker.kt`, shortened):

```kotlin
internal class SyncWorker @AssistedInject constructor(
    @Assisted private val appContext: Context,
    @Assisted workerParams: WorkerParameters,
    private val topicRepository: TopicsRepository,
    private val newsRepository: NewsRepository,
    ...
) : CoroutineWorker(appContext, workerParams), Synchronizer {

    override suspend fun doWork(): Result = withContext(ioDispatcher) {
        val syncedSuccessfully = awaitAll(
            async { topicRepository.sync() },
            async { newsRepository.sync() },
        ).all { it }
        if (syncedSuccessfully) Result.success() else Result.retry()
    }
}
```

**Transfer note:** `changeListSync` is a generic diff/apply algorithm over suspend lambdas — it has no dependency on WorkManager, Retrofit, or Room and can be reused verbatim; only swap `WorkManager`'s `CoroutineWorker` for an equivalent scheduler if the target stack doesn't use WorkManager.

---

### ARCH-11: Proto DataStore for preferences and small structured state

**Rule:** Store user preferences and small pieces of structured app state (followed topic IDs, onboarding-dismissed flag, sync change-list versions) in Proto DataStore, not `SharedPreferences` or ad-hoc files.

**Why:** Proto DataStore is type-safe (schema-defined via protobuf), transactional, and exposes changes as `Flow`, so preference reads compose naturally with the rest of the offline-first `Flow` pipeline instead of requiring manual `SharedPreferences.Listener` wiring.

**NIA excerpt** (`NiaPreferencesDataSource.kt`, shortened):

```kotlin
class NiaPreferencesDataSource @Inject constructor(
    private val userPreferences: DataStore<UserPreferences>,
) {
    val userData = userPreferences.data
        .map {
            UserData(
                bookmarkedNewsResources = it.bookmarkedNewsResourceIdsMap.keys,
                viewedNewsResources = it.viewedNewsResourceIdsMap.keys,
                followedTopics = it.followedTopicIdsMap.keys,
                useDynamicColor = it.useDynamicColor,
                shouldHideOnboarding = it.shouldHideOnboarding,
                // ...theme fields mapped from proto enums
            )
        }

    suspend fun setTopicIdFollowed(topicId: String, followed: Boolean) {
        userPreferences.updateData {
            it.copy {
                if (followed) followedTopicIds.put(topicId, true)
                else followedTopicIds.remove(topicId)
                updateShouldHideOnboardingIfNecessary()
            }
        } // in the real file this is wrapped in try/catch (IOException) with a Log.e
    }
}
```

**Transfer note:** DataStore is a Jetpack library independent of DI/network choice; under Koin/Ktor the wiring differs only in how `DataStore<UserPreferences>` is provided, not in how it's used.

---

### ARCH-12: Errors travel inside the stream via `catch` / `Result`, not `try/catch` in the ViewModel

**Rule:** Wrap suspend operations that can fail (especially sync/network calls) in a `Result`-returning helper (`suspendRunCatching`), and let failures propagate as part of the return value or as a `Flow.catch {}` operator — never wrap a ViewModel's stream collection in `try/catch`.

**Why:** A `try/catch` around a `Flow` collection in the ViewModel only catches exceptions at collection time and easily breaks structured concurrency (e.g. accidentally swallowing `CancellationException`). Wrapping at the source with `Result`/`catch` keeps cancellation working correctly and makes failure an explicit, typed part of the data flowing up.

**NIA excerpt** (`SyncUtilities.kt`):

```kotlin
private suspend fun <T> suspendRunCatching(block: suspend () -> T): Result<T> = try {
    Result.success(block())
} catch (cancellationException: CancellationException) {
    throw cancellationException
} catch (exception: Exception) {
    Log.i("suspendRunCatching", "Failed to evaluate a suspendRunCatchingBlock.", exception)
    Result.failure(exception)
}
```

Note it explicitly rethrows `CancellationException` rather than converting it to `Result.failure` — this is what preserves structured concurrency.

**Transfer note:** The pattern (rethrow `CancellationException`, wrap everything else as `Result`) is stack-agnostic and equally necessary whether the failing call is Retrofit, Ktor, or any other suspend API.
