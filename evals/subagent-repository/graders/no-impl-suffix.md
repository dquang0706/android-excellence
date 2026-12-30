---
type: regex
pattern: 'class\s+\w+Impl\b'
match: not_contains
target: { source: file, path: core/data/src/main/kotlin/com/example/data/NewsRepositories.kt }
---
