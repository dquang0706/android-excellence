---
type: regex
pattern: '(spotless|ktlint|detekt)\w*'
match: not_contains
target: { source: file, path: .github/workflows/build.yml }
---
