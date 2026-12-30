---
type: regex
pattern: '(withContext|flowOn|launch|async|CoroutineScope)\(\s*Dispatchers\.|\w\s*:\s*CoroutineDispatcher\s*=\s*Dispatchers\.'
match: not_contains
target: { source: file, path: core/data/src/main/kotlin/com/example/data/NewsRepositories.kt }
---
