---
type: regex
pattern: 'android-emulator-runner|connected\w*AndroidTest'
match: not_contains
target: { source: file, path: .github/workflows/build.yml }
---
