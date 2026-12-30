# Optional jobs

Add one only when the project already has the tests and the user wants the job. Replace the variant names with the project's own. None of these can be checked in a clean clone alone: say so in the report until they have run on GitHub.

## Screenshot tests (Roborazzi)

Runs on the JVM, so it needs no emulator. Add to the `build` job, before the unit tests:

```yaml
      - name: Screenshot tests
        run: ./gradlew verifyRoborazziDebug --continue
```

Add `**/build/outputs/roborazzi/` to the uploaded reports, so the comparison images can be seen.

**Baselines come from CI**, never from a workstation (TEST-7), because fonts render differently. Add this as `.github/workflows/record-screenshots.yml`. It is started by hand on the branch that changed the UI, and it is the only workflow that can write to the repository.

```yaml
name: Record screenshots

on:
  workflow_dispatch:

permissions:
  contents: write

jobs:
  record:
    if: github.ref_name != github.event.repository.default_branch
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: 17
      - uses: gradle/actions/setup-gradle@v6
        with:
          cache-provider: basic
      - run: ./gradlew recordRoborazziDebug
      - name: Commit the new baselines
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add -- '*.png'
          git diff --cached --quiet || git commit -m "test: update screenshot baselines"
          git push
```

- GitHub shows the "Run workflow" button only after this file is on the default branch.
- A push made with the built-in token does not start other workflows. Run `Build` by hand afterwards, or push another commit.

## Instrumented tests on an emulator

A separate job, so it runs beside `build`. Expect it to be the slowest and least stable one.

```yaml
  instrumented-tests:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: 17
      - uses: gradle/actions/setup-gradle@v6
        with:
          cache-provider: basic
      - name: Allow hardware acceleration
        run: |
          echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules
          sudo udevadm control --reload-rules
          sudo udevadm trigger --name-match=kvm
      - uses: reactivecircus/android-emulator-runner@v2
        with:
          api-level: 34
          arch: x86_64
          disable-animations: true
          script: ./gradlew connectedDebugAndroidTest
```

- **ARM-only apps.** Check `abiFilters`. The runner is x86_64, so an app without `x86_64` libraries needs an image that translates ARM: `target: google_apis` with API 30 or later. That is slow and does not cover every native library. Without a passing run, do not make this job a required check.
- **Gradle-managed devices.** If the build file defines one, replace the emulator action with `./gradlew <device>DebugAndroidTest -Pandroid.testoptions.manageddevices.emulator.gpu=swiftshader_indirect`. Keep the hardware acceleration step.

## Baseline profiles

Only for projects with a module that applies `androidx.baselineprofile`. Generation takes an emulator and many app starts, so run it by hand or on a schedule, not on pull requests.

Copy the instrumented-tests job into `.github/workflows/baseline-profile.yml`, with `workflow_dispatch` as its trigger. The profile module must define a Gradle-managed device. Replace the emulator step with:

```yaml
      - run: ./gradlew :app:generateBaselineProfile -Pandroid.testoptions.manageddevices.emulator.gpu=swiftshader_indirect
      - uses: actions/upload-artifact@v7
        with:
          name: baseline-profile
          path: app/src/**/generated/baselineProfiles/
          if-no-files-found: error
```

The user reviews the profile and commits it.
