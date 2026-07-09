# android-excellence

Plugin Claude Code chắt lọc best practices Android từ [Now in Android](https://github.com/android/nowinandroid) thành bộ skill + subagent. Mọi session làm việc với code Android trên máy của Ben — project greenfield lẫn codebase hiện có — sẽ tự áp dụng đúng chuẩn kiến trúc, modularization, Compose, testing và Kotlin conventions.

## Cài đặt

```
/plugin marketplace add ~/Documents/GitHub/android-excellence
/plugin install android-excellence@android-excellence
```

Push repo này lên GitHub khi muốn chia sẻ cho team (marketplace add có thể trỏ sang URL GitHub thay vì đường dẫn local).

## Danh sách skills + agent

8 skills (5 kiến thức, tự trigger theo nội dung đang code + 3 workflow, gọi bằng lệnh) và 1 subagent review.

| Tên | Loại | Khi nào dùng |
|---|---|---|
| `android-architecture` | Kiến thức | Viết/sửa ViewModel, Repository, UseCase, data source, screen state — tự trigger |
| `android-modularization` | Kiến thức | Tạo module mới, thêm dependency giữa modules, sửa `build.gradle.kts`/`settings.gradle.kts`/version catalog — tự trigger |
| `android-compose` | Kiến thức | Viết/sửa UI Compose, theming, component — tự trigger |
| `android-testing` | Kiến thức | Viết test, chọn test strategy, setup test infra — tự trigger |
| `kotlin-conventions` | Kiến thức | Viết bất kỳ code Kotlin nào trong project Android (kể cả module JVM thuần) — tự trigger |
| `new-feature` | Workflow | Gọi `/android-excellence:new-feature` khi cần scaffold một feature mới đúng chuẩn |
| `new-project` | Workflow | Gọi `/android-excellence:new-project` khi bootstrap một project Android greenfield |
| `android-review` | Workflow | Gọi `/android-review` trước khi merge để review diff theo checklist Android/Kotlin |
| `android-reviewer` (agent) | Agent | Được `/android-review` dispatch tự động khi diff lớn (>~50 dòng); review độc lập với context sạch, trả finding theo `file:line` |

## Workflow hằng ngày

### A. Task mới (feature chưa tồn tại)

1. Mở session mới tại repo project. (Project có graphify: hook `post-checkout` tự đảm bảo graph mới; nếu nghi ngờ, so commit trong `GRAPH_REPORT.md` với `HEAD` — lệch thì chạy `graphify update .`.)
2. Nêu yêu cầu. Yêu cầu lớn/mơ hồ — để `brainstorming` chạy trước, ra spec, rồi `writing-plans` ra plan file, rồi `executing-plans`.
3. Đến bước tạo module/screen: gọi `/android-excellence:new-feature` để scaffold khung đúng chuẩn.
4. Code phần thân: các knowledge skill tự trigger (không cần gọi tay), TDD dẫn nhịp viết test.
5. Kết thúc: `verification-before-completion` (build + test + spotless) rồi `/android-review` rồi commit/PR.

### B. Update feature có sẵn

1. Session mới — vào **Plan Mode** (Shift+Tab) để research trước khi sửa: dùng `graphify query "luồng X hoạt động thế nào"` / `explain "TenClass"` (nếu project có graph) thay vì grep hàng loạt, rồi Read đúng các file sẽ sửa, ra plan.
2. Duyệt plan rồi execute. Nếu là bug — dùng `systematic-debugging` thay vì đoán-sửa.
3. `/android-review` với scope branch diff, rồi verification, rồi commit.

### C. Sau khi code xong — có cần ghi log không?

**Không cần log cấu trúc, vẫn cần log ý định:**

- **Bỏ:** viết tay changelog/docs mô tả cấu trúc (kiểu "module X giờ gọi Y") — graph tự cập nhật qua hook `post-commit` (hoặc chạy `graphify update .` nếu chưa cài hook; sửa docs/ảnh thì `graphify extract --update` cho semantic pass).
- **Giữ:** plan file (cho task nhiều ngày — graph không biết "đang làm dở đến đâu"), commit message tốt (why của thay đổi), spec cho quyết định thiết kế. Graph chỉ biết code *đang thế nào*, không biết *vì sao*.

### D. Khi nào clear session (`/clear`)

- **Clear khi:** chuyển sang task không liên quan; vừa merge xong task cũ; context phình to vì exploration dài mà phần lớn không còn phục vụ việc hiện tại.
- **KHÔNG clear giữa chừng** khi đang execute plan. Nếu buộc phải dừng: plan file + spec chính là state — session mới chỉ cần nói "tiếp tục plan `docs/plans/xxx.md`" là `executing-plans` nạp lại đủ context.
- Quy tắc gọn: **1 task = 1 session**; task nhiều ngày = 1 plan file + nhiều session.

### E. Đầu session cần gì để agent có context ngay

- **Không cần gọi skill thủ công** — các knowledge skill tự trigger theo nội dung công việc; plugin cài 1 lần là có mặt ở mọi project.
- Context tức thời đến từ **CLAUDE.md của project** (Claude Code tự nạp): lệnh build/test theo variant, bảng module, stack chính, mục graphify (nếu có). `new-project` tự sinh file này; project có sẵn thì dùng template ở [`skills/new-project/references/claude-md-template.md`](skills/new-project/references/claude-md-template.md) (hoặc chạy `/init` rồi bổ sung theo template).
- Task tiếp diễn: câu đầu session nên trỏ thẳng vào plan/spec file đang dở.

## Tích hợp với superpowers, graphify & skills có sẵn

**Nguyên tắc phân vai:** superpowers = *process* (khi nào làm gì); android-excellence = *domain* (làm thế nào cho đúng chuẩn Android); graphify = *research* (hiểu cấu trúc codebase nhanh, per-project, optional). Process skill luôn chạy trước, domain skill áp dụng trong lúc thực thi.

| Tình huống | Thứ tự skill | Ghi chú chống conflict |
|---|---|---|
| Build feature mới, yêu cầu chưa rõ | `brainstorming` → `writing-plans` → `executing-plans`; android-* trigger trong lúc code | `new-feature` có gate: chưa có design được duyệt thì không scaffold |
| Research codebase trước khi plan | Plan Mode + `graphify query/explain/path` (nếu có graph) → `writing-plans` | Graphify thay grep ở pha research; khi **sửa** code vẫn phải Read nguyên file — graph không chứa nội dung code |
| Viết code kèm test | `test-driven-development` quyết định *khi nào* viết test; `android-testing` quyết định *cách viết* (fakes, Turbine, Truth) | Bổ trợ, không thay thế |
| Fix bug | `systematic-debugging` trước; android-* hỗ trợ pattern khi sửa | |
| Review trước merge | `/android-review` cho rule Android; `requesting-code-review`/coderabbit cho review tổng quát | Hai lớp review khác mục đích — có thể chạy cả hai với PR lớn |

Bảng đầy đủ (bao gồm case "Feature nhỏ, yêu cầu đã rõ", "Claim xong task", "Edge-to-edge/Navigation 3/AGP 9") nằm trong spec thiết kế tại `docs/superpowers/specs/2026-07-08-android-excellence-plugin-design.md` §7.

## CLAUDE.md cho project có sẵn

Project mới bootstrap bằng `/android-excellence:new-project` sẽ tự có `CLAUDE.md`. Với project **đã tồn tại**, copy template tại [`skills/new-project/references/claude-md-template.md`](skills/new-project/references/claude-md-template.md) vào root project rồi điền lệnh build/test/lint theo variant, bảng module, stack chính — đây chính là nguồn context đầu session (xem mục E ở trên). Có thể chạy `/init` trước để Claude Code tự phát hiện một phần, rồi bổ sung phần còn thiếu theo template.

## Phase sau (ngoài phạm vi hiện tại)

- Hook tự chạy `spotlessApply` sau khi edit file Kotlin.
- Skill CI/CD (GitHub Actions kiểu Now in Android), benchmark/baseline profiles.
- Skill riêng cho Navigation 3 migration (hiện đã có skill `navigation-3` cài sẵn trên máy, dùng trực tiếp).
- Tự động cài graphify trong `new-project` (hiện chỉ ghi hướng dẫn trong README — cài hay không là quyết định per-project của user).
