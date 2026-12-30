---
type: regex
pattern: 'actions/checkout@v[1-5]\b'
match: not_contains
target: { source: file, path: .github/workflows/build.yml }
---
