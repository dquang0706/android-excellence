---
name: android-verify
description: Use when Android code changes are finished and about to be reviewed, committed, or reported as working — builds, tests, and exercises the changed flow on an emulator, and states what was not verified.
---

# Android Verify

Answers one question: **does the changed behavior work in the running app?** Green unit tests and a debug build do not prove it: a missing permission, a broken DI binding, or two modules that disagree on a file format all compile and pass.

Run this before `android-review`. If verification leads to more edits, verify the affected part again.

## What to check

| Change | Required check |
|---|---|
| Any Kotlin | Build and unit tests for the affected modules |
| UI, navigation, DI, permissions, services, storage, or a contract between modules | The above, plus exercise the flow on an emulator |
| JNI, serialization, reflection, or R8 rules | The above, plus a release build — debug builds never run R8 |
| Manifest | The above, plus inspect the **merged** manifest, not the module's own |

A comment, a rename, or a pure function covered by tests needs only the first row.

## Procedure

1. **Find the commands** in the project's `CLAUDE.md`: build, test, and variant. Do not guess a variant.
2. **Build and test.** Stop on failure and fix the cause.
3. **Pick a device.** Run `adb devices` and note its serial. Name that serial in every command below; with several devices attached, a command without it can reach the wrong one.
   - Prefer a running emulator. If none is running, start an existing one (`android emulator list`, then `android emulator start <name>`).
   - Use a physical device only when the user asks for it.
   - Never uninstall the app or clear its data without asking. If an install fails because of a signature mismatch, report it; do not uninstall to get past it.
4. **Install and launch:** `android run --apks=<apk> --device=<serial>`. Without the `android` CLI, use `adb -s <serial> install -r <apk>` and `adb -s <serial> shell am start -n <package>/<activity>`.
5. **Drive the changed flow** as a user would, including one failure or empty case when the change affects it. Tap with `adb -s <serial> shell input tap <x> <y>`, using coordinates from the UI tree.
6. **Observe:**
   - UI tree: `android layout --device=<serial>`, adding `--diff` after each action. Without the CLI: `adb -s <serial> exec-out uiautomator dump /dev/tty`.
   - Visual changes: `adb -s <serial> exec-out screencap -p > <file>`, then look at the image. (`android screen capture` cannot target a device, so use it only when one is attached.)
   - Crashes and errors: `adb -s <serial> logcat -d -t 500 '*:E'`.
7. **Report** in the format below.

## Report

```text
Verified: <command or flow> → <what was observed>
Not verified: <what, and why>
```

- Report what you observed, not what should happen.
- With no emulator or device available, write `Not verified: runtime behavior — no device available`. Never say or imply that the change works in the app.
- Omit `Not verified` only when every required check in the table ran.

## Red flags

| Thought | Reality |
|---|---|
| "Tests pass, so it works" | Tests on both sides of a boundary can pass while the two sides disagree. |
| "It's only a label change" | Then the check takes a minute: open the screen and read the label. |
| "There's no emulator, so I'll skip this quietly" | Skipping is fine when you must; hiding it is not. Report it. |
| "The debug build is enough" | R8 removes or renames code only in release builds. |
