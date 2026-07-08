# Design: Plugin `android-excellence`

> **Ngày:** 2026-07-08 | **Trạng thái:** Chờ user duyệt spec
> **Nguồn tinh túy:** [nowinandroid](https://github.com/android/nowinandroid) (checkout local: `~/Documents/GitHub/nowinandroid`)

## 1. Mục tiêu

Plugin Claude Code chắt lọc best practices từ nowinandroid (NIA) thành bộ skill + subagent, để mọi session làm việc với code Android trên máy của Ben đều tự áp dụng đúng chuẩn kiến trúc, modularization, Compose, testing và Kotlin conventions — dùng được cho **cả project greenfield lẫn codebase hiện có**.

**Thành phần:** 8 skills (5 kiến thức + 3 workflow) + 1 subagent `android-reviewer`.

## 2. Nguyên tắc thiết kế

1. **Nguyên tắc trước, stack sau.** Mỗi pattern nêu rõ *why* (nguyên tắc), minh họa bằng code trích từ NIA (Hilt, Room, Retrofit, Compose, Proto DataStore), kèm ghi chú áp dụng khi project dùng lib khác (Koin, Ktor…).
2. **Self-contained.** References chứa code trích trực tiếp từ NIA (đã rút gọn), KHÔNG trỏ đường dẫn sang checkout local của NIA. Plugin dùng được ở mọi máy.
3. **Progressive disclosure.** SKILL.md ngắn (~100 dòng): nguyên tắc cốt lõi + red-flags table + trỏ references. Chi tiết nằm trong `references/*.md`, Claude chỉ đọc phần cần.
4. **Single source of truth.** Checklist review đặt một nơi (`skills/android-review/references/checklist.md`); cả skill `/android-review` lẫn agent `android-reviewer` cùng đọc qua `${CLAUDE_PLUGIN_ROOT}`.
5. **Chống over-engineering.** Không có catalog GoF, không có rule Clean Architecture cứng nhắc. NIA docs ghi rõ: "Easy for developers to understand, nothing too experimental". Checklist review có mục riêng phát hiện abstraction thừa.
6. **Bổ trợ, không thay thế superpowers.** android-excellence là bộ *implementation/domain skills*; process skills của superpowers (brainstorming, writing-plans, TDD, systematic-debugging…) vẫn điều khiển quy trình. Chi tiết ở §7.
7. **Graphify là soft dependency.** Graphify cài theo từng project; plugin không bắt buộc. Các skill có bước tìm hiểu cấu trúc sẽ ghi: "nếu project có `graph.json`/`graphify-out/` → ưu tiên `graphify query/explain/path` thay grep; nếu không → dùng Grep/Glob bình thường." Chi tiết ở §7–§8.
8. **Ngôn ngữ.** Nội dung skill/agent bằng tiếng Anh (trigger matching chính xác, Claude đọc). README plugin bằng tiếng Việt.

## 3. Cấu trúc repo & đóng gói

```
~/Documents/GitHub/android-excellence/
├── .claude-plugin/
│   ├── plugin.json            # name: android-excellence, version, description
│   └── marketplace.json       # để add làm local marketplace
├── README.md                  # tiếng Việt: cách cài, mô tả skill, workflow hằng ngày (§8), template CLAUDE.md
├── agents/
│   └── android-reviewer.md
├── docs/superpowers/specs/    # design docs (file này)
└── skills/
    ├── android-architecture/
    │   ├── SKILL.md
    │   └── references/{ui-layer.md, data-layer.md, domain-layer.md}
    ├── android-modularization/
    │   ├── SKILL.md
    │   └── references/{module-catalog.md, convention-plugins.md}
    ├── android-compose/
    │   ├── SKILL.md
    │   └── references/{design-system.md, patterns.md}
    ├── android-testing/
    │   ├── SKILL.md
    │   └── references/{local-tests.md, ui-tests.md}
    ├── kotlin-conventions/
    │   ├── SKILL.md
    │   └── references/{coroutines-flow.md, di-conventions.md, naming-idioms.md}
    ├── new-feature/
    │   └── SKILL.md
    ├── new-project/
    │   ├── SKILL.md
    │   └── references/{gradle-skeleton.md, claude-md-template.md}
    └── android-review/
        ├── SKILL.md
        └── references/checklist.md
```

**Cài đặt:** `/plugin marketplace add ~/Documents/GitHub/android-excellence` → `/plugin install android-excellence`. Push lên GitHub khi muốn chia sẻ team.

## 4. Skill kiến thức (5) — tự kích hoạt

Format chung mỗi SKILL.md: frontmatter (name + description dạng "Use when…"), nguyên tắc cốt lõi, red-flags table (thought → reality), bảng trỏ references.

### 4.1 `android-architecture`

- **Trigger:** viết/sửa ViewModel, Repository, UseCase, data source, screen state.
- **SKILL.md:** 3 layers (data/domain/UI) theo official guidance; UDF — events flow down, data flows up; mọi data đi qua Kotlin Flow streams; offline-first là mặc định; domain layer là optional — chỉ thêm use case khi logic được tái sử dụng bởi ≥2 ViewModel hoặc đủ phức tạp.
- **references/ui-layer.md:** UiState sealed interface (Loading/Success/Error) per screen; `stateIn(viewModelScope, WhileSubscribed(5_000), initial)`; ViewModel không tham chiếu Android framework classes (trừ `SavedStateHandle`); nav args qua `SavedStateHandle`; expose `StateFlow<UiState>` duy nhất, không expose mutable state.
- **references/data-layer.md:** repository interface + offline-first impl; Room là source of truth, network chỉ để sync; pattern `Synchronizer`/`syncWith` + WorkManager cho background sync; Proto DataStore cho user preferences; error đưa vào stream qua `Result`/`asResult()` thay vì try/catch rải rác.
- **references/domain-layer.md:** use case là class thuần Kotlin với operator `invoke`, không state; khi nào cần (combine nhiều repo, logic tái sử dụng) và khi nào KHÔNG cần (pass-through repo call).

### 4.2 `android-modularization`

- **Trigger:** tạo module mới, thêm dependency giữa modules, sửa `build.gradle.kts`/`settings.gradle.kts`/version catalog.
- **SKILL.md:** bảng quy tắc dependency cứng:
  - `app` → mọi `feature` + `core` cần thiết
  - `feature:X:impl` → chỉ `feature:Y:api` (không bao giờ `impl` khác) + các `core` cần
  - `feature:X:api` → không phụ thuộc feature nào khác; chỉ chứa navigation keys
  - `core` → chỉ `core` khác; KHÔNG BAO GIỜ → `feature`/`app`
  - class dùng bởi 1 feature → để trong feature đó; dùng chung → chuyển vào `core` phù hợp
- **references/module-catalog.md:** trách nhiệm từng loại core module theo NIA: `model` (JVM thuần, không Android), `common`, `network`, `database`, `datastore`, `data`, `domain`, `designsystem`, `ui`, `navigation`, `testing`, `*-test`.
- **references/convention-plugins.md:** cơ chế `build-logic` included build; danh sách convention plugins NIA (AndroidApplication, AndroidLibrary, AndroidFeature api/impl, Hilt, Room, Compose…) với code mẫu rút gọn; version catalog `libs.versions.toml`; spotless + lint config.

### 4.3 `android-compose`

- **Trigger:** viết/sửa UI Compose, theming, component.
- **SKILL.md:** stateless composable + state hoisting (composable nhận state + lambdas, không nhận ViewModel); `Modifier` là param có default, đứng đầu nhóm optional params; screen-level composable tách 2 tầng (route-level nhận ViewModel, screen-level thuần state — testable/previewable); mọi component có `@Preview`.
- **references/design-system.md:** module `core/designsystem` (component thuần: NiaButton, NiaTheme, NiaIcons — không phụ thuộc model) vs `core/ui` (composite gắn model domain); theming Material 3 (color scheme, dynamic color, dark theme); catalog app pattern để duyệt component.
- **references/patterns.md:** LazyColumn/Grid với `key` ổn định; `remember`/`derivedStateOf` đúng chỗ; `collectAsStateWithLifecycle`; adaptive layout với WindowSizeClass; edge-to-edge insets (chi tiết migration → defer sang skill `edge-to-edge` có sẵn).

### 4.4 `android-testing`

- **Trigger:** viết test, hỏi test strategy, setup test infra.
- **SKILL.md:** triết lý **test doubles thay vì mocking framework** — fake implement interface thật (vd. `FakeUserDataRepository` với `MutableStateFlow` backing), đặt trong module `*-test` tái sử dụng được; test hành vi qua public API, không test implementation details.
- **references/local-tests.md:** Turbine cho Flow assertions; Truth; `MainDispatcherRule`; pattern test ViewModel với fake repos; code mẫu fake từ NIA.
- **references/ui-tests.md:** `ComposeTestRule` + `ComponentActivity` cho feature tests; test lớn ở `:app` với `MainActivity`; Roborazzi screenshot tests (không check ảnh vào repo từ máy dev — CI generate); Hilt testing (`HiltTestRunner`, `data-test` module thay module thật); Gradle-managed devices.

### 4.5 `kotlin-conventions`

- **Trigger:** viết code Kotlin bất kỳ trong project Android (kể cả module JVM thuần).
- **SKILL.md:** các rule xuyên suốt:
  - **Coroutines/Flow:** không hardcode dispatcher — inject qua qualifier (`@Dispatcher(IO)` pattern từ `NiaDispatchers.kt`); không `GlobalScope` — inject `@ApplicationScope`; `flowOn` ở data layer, không ở ViewModel; cold flow từ repo, hot flow (`stateIn`) chỉ ở state holder.
  - **Error handling:** sealed `Result<T>` (Loading/Success/Error) + `Flow<T>.asResult()` trong `core/common` — exception vào stream, không try/catch rải rác.
  - **Naming:** interface là danh từ sạch (`NewsRepository`); impl prefix theo cách hiện thực: `OfflineFirst*`, `Default*`, `Retrofit*`, `Demo*`, `Fake*` — đọc tên biết chiến lược.
  - **DI:** constructor injection duy nhất; `@Binds` interface→impl; qualifier annotation, không named string.
  - **Idioms:** `val` + immutable collections mặc định; sealed interface để model state; cấm `!!`; data class cho model thuần.
- **references/coroutines-flow.md**, **references/di-conventions.md**, **references/naming-idioms.md:** chi tiết + code mẫu từng nhóm.

## 5. Skill workflow (3) — gọi bằng lệnh

### 5.1 `/android-excellence:new-feature`

Scaffold feature mới đúng chuẩn. Checklist:
1. **Gate:** nếu yêu cầu/design của feature chưa rõ → dừng, chạy `superpowers:brainstorming` trước. Skill này thuộc pha implementation.
2. Hỏi tên feature + screens + data cần (1 câu, multiple choice khi được).
3. **Phát hiện cấu trúc project hiện có:** nếu có graph (`graph.json`) → `graphify query`/`explain` để tìm NavHost, cấu trúc module, pattern hiện có; nếu không → Grep/Glob. Project có api/impl split → theo đó; cấu trúc phẳng → theo cấu trúc đang có, chỉ áp nguyên tắc dependency. KHÔNG áp đặt cấu trúc NIA lên project không dùng nó.
4. Tạo `feature/<name>/api` (nav keys) + `feature/<name>/impl` (Screen route-level + screen-level, ViewModel, UiState, DI module) — hoặc tương đương theo cấu trúc project.
5. Wire vào NavHost ở `app`.
6. Tạo test skeleton: ViewModel test (với fakes) + screenshot test.
7. Build + `spotlessApply` (nếu có) xác nhận xanh.

### 5.2 `/android-excellence:new-project`

Bootstrap greenfield **tối thiểu** (không copy nguyên bộ build-logic đồ sộ của NIA):
1. Hỏi: package name, minSdk, cần network/database không (YAGNI — không tạo module thừa).
2. Tạo: `settings.gradle.kts`, `libs.versions.toml`, `build-logic` với 3-4 convention plugins tối thiểu (AndroidApplication, AndroidLibrary, AndroidFeature, Hilt), spotless.
3. Module skeleton: `app`, `core/model`, `core/designsystem`, `core/data` (nếu cần), 1 feature mẫu.
4. **Sinh `CLAUDE.md` cho project** theo template (mô phỏng AGENTS.md của NIA): lệnh build/test/lint theo variant, bảng module, stack chính — đây là nguồn context đầu session (§8). Template có mục Graphify (commands + rule ưu tiên query) chỉ thêm khi project cài graphify.
5. Build xanh trước khi bàn giao.
- **references/gradle-skeleton.md:** template các file gradle rút gọn từ NIA.
- **references/claude-md-template.md:** template CLAUDE.md — cũng dùng được cho project có sẵn (README hướng dẫn copy).

### 5.3 `/android-review`

Orchestrator mỏng:
1. Xác định scope: working diff / branch diff / PR number.
2. Diff < ~50 dòng → review inline theo checklist. Diff lớn hơn → dispatch subagent `android-reviewer`.
3. Relay findings: **Blocker / Should fix / Nit**, mỗi finding kèm `file:line` + rule bị vi phạm.
- **references/checklist.md** (single source of truth) — checklist tổng hợp từ 5 skill kiến thức, gồm các mục chính: vi phạm dependency rule giữa modules; ViewModel expose mutable state; composable nhận ViewModel thay vì state; hardcode dispatcher/GlobalScope; hardcode màu/size thay vì design system token; `collectAsState` thay vì `collectAsStateWithLifecycle`; thiếu test cho logic mới; mock framework thay vì fake; **over-engineering** (UseCase pass-through, interface 1-impl không lý do, abstraction thừa); naming sai convention.

## 6. Subagent `android-reviewer`

File `agents/android-reviewer.md`:
- **description:** "Use when reviewing Android/Kotlin code changes for best-practice compliance — architecture, module boundaries, Compose, testing, conventions."
- **tools:** Read, Grep, Glob, Bash (read-only intent; Bash cho `git diff`/`git log`, và `graphify query/explain/path` khi project có graph).
- **model:** inherit.
- **Body — quy trình:** (1) đọc checklist từ `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md`; (2) lấy diff theo scope được giao; (3) đọc code xung quanh mỗi hunk để hiểu context — không phán trên diff cô lập; project có graph → dùng `graphify explain`/`path` trace nhanh dependency giữa modules (edges `imports`/`calls`) khi check dependency rules; (4) mỗi finding phải map về 1 rule trong checklist, có `file:line`, phân loại Blocker/Should fix/Nit; (5) verify từng finding **bằng đọc code thật** trước khi báo — graph chỉ có cấu trúc, không có nội dung code, không được kết luận chỉ từ graph; (6) không đề xuất refactor ngoài scope diff.
- **Giá trị:** context sạch — không bị thiên vị bởi session đã viết code.

## 7. Tích hợp với superpowers, graphify & skills có sẵn

**Nguyên tắc phân vai:** superpowers = *process* (khi nào làm gì); android-excellence = *domain* (làm thế nào cho đúng chuẩn Android); graphify = *research* (hiểu cấu trúc codebase nhanh, per-project, optional). Process skills luôn chạy trước, domain skills áp dụng trong lúc thực thi — đúng "Skill Priority" mà `using-superpowers` quy định. Không có conflict về nguyên tắc, chỉ cần ghi rõ ranh giới trong từng skill.

| Tình huống | Thứ tự skill | Ghi chú chống conflict |
|---|---|---|
| Build feature mới, yêu cầu chưa rõ | `brainstorming` → `writing-plans` → `executing-plans`; android-* trigger trong lúc code | `new-feature` có gate ở bước 1: chưa có design được duyệt thì không scaffold (tôn trọng HARD-GATE của brainstorming) |
| Feature nhỏ, yêu cầu đã rõ | `/new-feature` trực tiếp | Scaffold là implementation, không cần brainstorm lại |
| Research codebase trước khi plan | Plan Mode + `graphify query/explain/path` (nếu có graph) → `writing-plans` | Graphify thay grep ở pha research; khi **sửa** code vẫn Read nguyên file — graph không chứa nội dung code |
| Viết code kèm test | `test-driven-development` quyết định *khi nào* viết test; `android-testing` quyết định *cách viết* (fakes, Turbine, Truth) | Bổ trợ, không thay thế |
| Fix bug | `systematic-debugging` trước; android-* hỗ trợ pattern khi sửa | |
| Review trước merge | `/android-review` cho rule Android; `requesting-code-review`/coderabbit cho review tổng quát | Hai lớp review khác mục đích — có thể chạy cả hai với PR lớn |
| Claim "xong task" | `verification-before-completion`: build + test + `spotlessApply` | CLAUDE.md project cung cấp đúng lệnh verify theo variant |
| Edge-to-edge, Navigation 3, AGP 9 | Dùng skill chuyên dụng có sẵn trên máy (`edge-to-edge`, `navigation-3`, `agp-9-upgrade`) | android-compose/architecture chỉ trỏ sang, KHÔNG lặp nội dung — tránh 2 nguồn hướng dẫn lệch nhau |

**Điểm giao cần ghi rõ trong nội dung skill (khi viết):**
- `new-feature` SKILL.md mở đầu bằng gate brainstorming (§5.1 bước 1).
- `android-testing` SKILL.md ghi: "This skill governs *how* to test; follow superpowers:test-driven-development for *when*."
- `android-review` SKILL.md ghi: không thay thế review process chung; nó là lớp domain-specific.
- Mọi chỗ nhắc graphify đều kèm điều kiện "if graph exists" + fallback Grep/Glob (soft dependency, §2.7).

## 8. Quy trình làm việc hằng ngày (ghi vào README plugin)

### A. Task mới (feature chưa tồn tại)

1. Mở session mới tại repo project. (Project có graphify: hook `post-checkout` tự đảm bảo graph mới; nếu nghi ngờ, so commit trong `GRAPH_REPORT.md` với `HEAD` → lệch thì `graphify update .`.)
2. Nêu yêu cầu. Yêu cầu lớn/mơ hồ → để `brainstorming` chạy → spec → `writing-plans` ra plan file → `executing-plans`.
3. Đến bước tạo module/screen: `/android-excellence:new-feature` scaffold khung đúng chuẩn.
4. Code phần thân: knowledge skills tự trigger (không cần gọi tay), TDD dẫn nhịp test.
5. Kết thúc: `verification-before-completion` (build + test + spotless) → `/android-review` → commit/PR.

### B. Update feature có sẵn

1. Session mới → vào **Plan Mode** (Shift+Tab) để research trước khi sửa: `graphify query "luồng X hoạt động thế nào"` / `explain "TenClass"` (nếu có graph) thay vì grep hàng loạt, rồi Read đúng các file sẽ sửa → ra plan (khớp workflow [[Claude_Code_Plan_Mode]] + [[Graphify]] trong Knowledge Vault).
2. Duyệt plan → execute. Là bug → `systematic-debugging` thay vì đoán-sửa.
3. `/android-review` với scope branch diff → verification → commit.

### C. Sau khi code xong — có cần ghi log không?

**Không cần log cấu trúc, vẫn cần log ý định:**
- **Bỏ:** viết tay changelog/docs mô tả cấu trúc ("module X giờ gọi Y") — graph tự cập nhật qua hook `post-commit` (`graphify update .` nếu chưa cài hook; sửa docs/ảnh thì `graphify extract --update` semantic pass).
- **Giữ:** plan file (task nhiều ngày — graph không biết "đang làm dở đến đâu"), commit message tốt (why của thay đổi), spec cho quyết định thiết kế. Graph chỉ biết code *đang thế nào*, không biết *vì sao*.

### D. Khi nào clear session (`/clear`)

- **Clear khi:** chuyển sang task không liên quan; vừa merge xong task cũ; context phình to vì exploration dài mà phần lớn không còn phục vụ việc hiện tại.
- **KHÔNG clear giữa chừng** khi đang execute plan. Nếu buộc phải dừng: plan file + spec chính là state — session mới chỉ cần "tiếp tục plan `docs/plans/xxx.md`" là `executing-plans` nạp lại đủ context.
- Quy tắc gọn: **1 task = 1 session**; task nhiều ngày = 1 plan file + nhiều session.

### E. Đầu session cần gì để agent có context ngay

- **Không cần gọi skill thủ công** — knowledge skills tự trigger theo nội dung công việc; plugin cài 1 lần là có mặt ở mọi project.
- Context tức thời đến từ **CLAUDE.md của project** (Claude Code tự nạp): lệnh build/test theo variant, bảng module, stack, mục graphify (nếu có). `new-project` tự sinh file này; project có sẵn thì dùng template trong `references/claude-md-template.md` (hoặc chạy `/init` rồi bổ sung theo template).
- Task tiếp diễn: câu đầu session trỏ vào plan/spec file đang dở.

## 9. Quy trình triển khai nội dung

1. Viết từng skill theo chuẩn `superpowers:writing-skills` (frontmatter, description "Use when…", red-flags table, test trước khi ship).
2. **Chắt lọc từ code thật:** khi viết mỗi reference file, đọc file nguồn tương ứng trong NIA checkout và trích đoạn tiêu biểu đã rút gọn — không viết từ trí nhớ. Map nguồn chính:
   - ui-layer ← `feature/foryou/.../ForYouViewModel.kt`, `OnboardingUiState.kt`
   - data-layer ← `core/data/.../OfflineFirstNewsRepository.kt`, `sync/`
   - conventions ← `core/common/.../NiaDispatchers.kt`, `Result.kt`, `DispatchersModule.kt`
   - convention-plugins ← `build-logic/convention/`
   - design-system ← `core/designsystem/`, `app-nia-catalog`
   - testing ← `core/testing/`, `core/data-test/`, các `*ViewModelTest.kt`
3. Thứ tự build: 5 skill kiến thức → checklist.md (tổng hợp từ 5 skill) → agent + `/android-review` → `new-feature` → `new-project` → README (workflow §8 + template CLAUDE.md).

## 10. Kiểm chứng (trước khi coi là xong)

- Mỗi skill kiến thức: session thử yêu cầu Claude viết code thuộc phạm vi skill (vd. 1 ViewModel mới) → xác nhận pattern được áp dụng đúng, skill được trigger.
- `/android-review`: chạy trên đoạn code **cố tình vi phạm** ≥5 rule → xác nhận bắt được, phân loại đúng mức độ.
- `new-feature`: chạy thử trên 1 project test → build xanh.
- `new-project`: bootstrap 1 project mới → build xanh, CLAUDE.md được sinh.
- Plugin cài được qua local marketplace, skills + agent xuất hiện trong danh sách.

## 11. Ngoài phạm vi (phase sau)

- Hook tự chạy `spotlessApply` sau khi edit file Kotlin.
- Skill CI/CD (GitHub Actions của NIA), benchmark/baseline profiles.
- Skill riêng cho Navigation 3 migration (đã có skill `navigation-3` cài sẵn).
- Tự động cài graphify trong `new-project` (hiện chỉ ghi hướng dẫn trong README — cài hay không là quyết định per-project của user).

## 12. Decisions log

| # | Quyết định | Lý do |
|---|-----------|-------|
| D1 | Dùng cho cả greenfield + codebase hiện có | Yêu cầu user |
| D2 | Đóng gói plugin riêng (repo + marketplace.json) | User chọn — version hoá, chia sẻ team được |
| D3 | Cover đủ 4 mảng + `kotlin-conventions` tách riêng | Conventions trigger cả khi viết Kotlin thuần, không chỉ khi đụng architecture |
| D4 | Cả skill kiến thức lẫn workflow | User chọn |
| D5 | Nguyên tắc + stack NIA, không bám 100% stack | Áp dụng được khi project dùng lib khác |
| D6 | Không GoF catalog / Clean Architecture dogma | NIA cố tình "nothing too experimental"; chống over-engineering |
| D7 | Subagent `android-reviewer` vào scope ngay từ đầu | User yêu cầu |
| D8 | References self-contained, không trỏ NIA checkout | Plugin portable |
| D9 | Superpowers = process, android-excellence = domain; gate brainstorming trong `new-feature` | User yêu cầu ghi rõ cách kết hợp + chống conflict |
| D10 | Context đầu session qua CLAUDE.md project (template kèm plugin), không qua gọi skill thủ công | User yêu cầu "đủ context ngay đầu session"; 1 task = 1 session |
| D11 | Graphify tích hợp dạng soft dependency; bỏ log cấu trúc (graph tự update qua hook), giữ plan file/commit message cho intent | User yêu cầu; graph chứa cấu trúc, không chứa why/tiến độ |
