# 前端开发 Skills

面向 AI 编程助手的前端研发技能集合，共 **16 个 Skills**。使用 `frontend-ai-workflow` 组织多阶段交付，也可以直接选择一个专项技能完成手头任务。

## 选择技能

| 任务 | 技能 | 主要交付 |
| --- | --- | --- |
| 开发功能并完成相关验证 | [frontend-ai-workflow](frontend-ai-workflow/SKILL.md) | 按需选择阶段，分层实现，汇总验收与测试结果 |
| 理解项目或定位功能入口 | [project-analysis](project-analysis/SKILL.md) | 入口、路由、数据流、影响范围与真实命令 |
| 建立或维护工程约定 | [project-rules](project-rules/SKILL.md) | 有依据的项目指引、编辑器规则或检查配置 |
| 梳理 PRD 与验收条件 | [requirement-analysis](requirement-analysis/SKILL.md) | 页面状态、业务分支、接口依赖和可测试场景 |
| 排查白屏、竞态或失败用例 | [frontend-debug](frontend-debug/SKILL.md) | 复现、根因证据、按授权修复与回归验证 |
| 定位前端性能瓶颈并验证优化效果 | [performance-optimization](performance-optimization/SKILL.md) | 可复现的基线、瓶颈证据、前后指标与回归结果 |
| 根据设计稿或截图实现页面 | [design-to-code](design-to-code/SKILL.md) | 组件复用、布局与交互、实际预览差异 |
| 对接或调整接口 | [api-integration](api-integration/SKILL.md) | 契约与字段映射、类型、请求、Mock 和联调结果 |
| 验证完整浏览器流程 | [e2e-testing](e2e-testing/SKILL.md) | 验收用例、执行结果与失败证据 |
| 判断候选版本是否具备发布条件 | [release-check](release-check/SKILL.md) | 版本对应的检查矩阵、阻塞项和发布建议 |
| 撰写发布说明或更新 CHANGELOG | [release-notes](release-notes/SKILL.md) | 面向目标读者的版本变化、兼容性与升级说明 |
| 审查本次改动或 PR | [code-review](code-review/SKILL.md) | 问题位置、证据、修复建议与合入结论 |
| 盘点和治理全项目存量问题 | [all-code-reviews-kills](all-code-reviews-kills/SKILL.md) | P0–P3 清单与经确认后的分批修复 |
| 起草提交信息或提交改动 | [git-commit](git-commit/SKILL.md) | 匹配仓库风格的提交信息与选择性提交 |
| 恢复代码、撤销合并或处理分支 | [git-handle](git-handle/SKILL.md) | 诊断、操作方案、必要备份与结果验证 |
| 复盘与 AI 协作中的重复工作和返工 | [upskill](upskill/SKILL.md) | 按返工成本排序的改进建议、证据和实施规模，选定后再落地 |

## 如何配合使用

在 Codex 中输入 `$frontend-ai-workflow` 打开[交互菜单](frontend-ai-workflow/references/workflow-menu.md)。选择 `11` 自由组合任务，或回复“看看模板”。已知目标时可以直接发送一行请求。

```text
$frontend-ai-workflow F2 -D1 +C4 M2 为订单列表增加状态筛选，切换状态回到第一页。
$frontend-ai-workflow A3+A4 M4 评估商品导入需求，只给方案。
$frontend-ai-workflow F7 为价格计算补充边界用例并汇总测试结果。
```

第一行从列表筛选模板移除变更审查，加入浏览器回归，按关键节点确认。可查看[八套场景模板和完整示例](frontend-ai-workflow/references/workflow-presets.md)及[自定义任务编号](frontend-ai-workflow/references/task-catalog.md)。每套模板都可以增删任务，也可以用自然语言描述范围。

直接指定目标和任务时默认全自动执行（M1）。还可以选关键节点确认（M2）、逐步确认（M3）或仅生成方案（M4）。同一会话中可说“查看进度”“追加 C4”“跳过 D1”“重试 C3”“暂停”或“继续”。[执行与恢复规则](frontend-ai-workflow/references/execution.md)说明了哪些结果需要重验。

专项技能可以独立使用。主工作流先识别任务，只读取适用的专项技能，在每个阶段传递目标、约束、验收编号、相关文件和验证结果。

一次完整功能通常按下列顺序推进。没有设计输入、接口变化或发布要求时，跳过对应步骤并说明范围。

```text
项目上下文、规则与验证基线 → 需求与验收条件 → 按复杂度确定方案
  → 类型、API、业务逻辑、UI 分层实现并同步测试
  → 对最终代码复验，按需做浏览器验证、真实联调和审查
  → 返工后重跑原失败用例和受影响的检查
  → 汇总交付结果
  → 用户要求时提交
  → 用户要求时检查候选版本的发布条件
```

- 常规任务在授权范围内连续实施，分阶段报告。阻塞性的业务歧义或超出授权范围的架构、依赖及外部操作需要确认。可以明确要求逐层 Review。
- 修改前记录现有 Git 状态和适用检查基线。跨层迁移可合并验证。实现完成后重新检查类型、lint、单元和组件测试、覆盖率、构建及适用的端到端场景，区分新增和遗留问题。
- 单元测试配置与报告细则见[测试指南](frontend-ai-workflow/references/testing.md)。报告包含执行摘要、四维覆盖率、失败详情、未覆盖代码和质量评估。
- Mock 测试、真实接口联调和浏览器测试分别记录。没有执行的检查标为未验证。
- 审查本次开发时核对工作区、暂存区、未跟踪文件和相关提交。仅审查 PR 或暂存区时只看对应版本。可在目标仓库运行 [review_scope.py](code-review/scripts/review_scope.py) 分组列出改动。
- 分析、审查和提交信息草稿默认只读。开发和治理授权不含暂存、提交、推送、合并或部署。普通报告只评价任务与测试，发布建议由 `release-check` 按必需项判为暂缓发布、证据不足或可发布。

## 技能格式

各技能以 [Agent Skills 规范](https://agentskills.io/specification) 为基础。目录名与 YAML 中的 `name` 一致，`description` 说明技能的用途与触发场景。两个 `---` 之间是 YAML 元数据，其后是 Markdown 正文。`upskill` 使用 [Claude Code 的调用控制字段](https://code.claude.com/docs/en/skills#control-who-invokes-a-skill) `disable-model-invocation: true`，在 Claude Code 中只能由用户手动调用。

常规技能正文参考 [code-review 的结构](code-review/SKILL.md#when-to-use-this-skill)，依次写双语标题、简要说明、使用场景、硬性安全规则和分阶段流程。示例和资源按需添加。`upskill` 保留英文原文和九步复盘流程。Claude Code 中的 `allowed-tools` 会预先批准工具调用，本仓库只在正文说明工具用途，保留正常的权限检查。

## 安装与使用

在 [Claude Code](https://code.claude.com/docs/en/skills) 中，将所需技能目录完整复制到项目的 `.claude/skills/` 或个人目录 `~/.claude/skills/`，用 `/release-notes` 等命令调用。下文以 Codex 的 `$技能名` 语法举例。

以支持本仓库技能格式的 Codex 为例，将需要的技能目录完整复制到目标项目的 `.agents/skills/`，或用户目录 `~/.agents/skills/`。保留目录里的 `SKILL.md` 和已有资源。技能格式、发现位置与调用方式可参阅 [Codex 官方技能说明](https://developers.openai.com/codex/skills/)。

| 使用方式 | 复制哪些目录 |
| --- | --- |
| 独立使用 | 复制所需技能目录并保留其中的资源文件 |
| 完整流程 | 将本仓库全部技能目录复制到同一级目录 |
| 最小安装 | 只复制 `frontend-ai-workflow/` 也可使用核心分层开发与单测指南，专项能力按已安装项和实际工具执行 |

### 整套安装与更新

从仓库根目录运行[同步工具](scripts/sync_skills.py)，需要 Python 3.12+ 和 PyYAML。默认目标为 `$CODEX_HOME/skills`，未设置时用 `~/.codex/skills`。已有安装在其他位置时，用 `--target` 指向实际技能根目录，避免重复安装。

```powershell
python scripts/sync_skills.py --check
python scripts/sync_skills.py --apply
python scripts/sync_skills.py --check
```

默认只读比对文件路径与 SHA-256。退出码 0 表示一致，1 表示存在差异，2 表示出错。先核对新增、修改和移除清单。`--apply` 会整目录替换有差异的同名技能，将旧目录和本地自定义文件保存在技能根目录旁的 `skill-backup-*` 中，打印备份路径。更新失败时自动尝试恢复。其他技能保持原状。若要保留本地定制，请先合并到来源或改用独立目标目录。

### 单独安装

例如只安装端到端测试技能，先把 `$project` 换成目标项目的实际路径，再从本仓库根目录运行以下 PowerShell 命令。已有同名技能时先核对差异。

```powershell
$project = 'E:\code\my-frontend'
if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw '请检查目标项目路径' }
$destination = Join-Path $project '.agents/skills'
if (Test-Path -LiteralPath (Join-Path $destination 'e2e-testing')) { throw '目标技能已存在' }
New-Item -ItemType Directory -Path $destination -Force | Out-Null
Copy-Item -LiteralPath './e2e-testing' -Destination $destination -Recurse
```

在目标项目打开 Codex，用 `/skills` 查看技能列表，输入 `$技能名` 显式使用。新增或修改后没有生效时重启会话。

全量治理目录已从 `all-code-reviews/` 更名为 `all-code-reviews-kills/`，技能名保持 `all-code-reviews-kills`。同步工具会就地更新旧目录，避免重复安装。建议与 `code-review/` 同级安装，以复用其审查指南。

### 独立使用示例

| 技能 | 可直接发送的请求 |
| --- | --- |
| `project-analysis` | `$project-analysis` 追踪订单列表从路由、筛选状态到请求和渲染的链路，列出改动入口和测试命令。 |
| `project-rules` | `$project-rules` 根据已有配置和代码更新根目录 AGENTS.md，保留子目录规则，暂不改 lint 配置。 |
| `requirement-analysis` | `$requirement-analysis` 拆解订单状态筛选需求，明确分页重置、快速切换、空态和失败恢复的验收条件。 |
| `frontend-debug` | `$frontend-debug` 复现订单筛选时旧响应覆盖新列表的问题，最小修复并补回归测试，连续完成。 |
| `performance-optimization` | `$performance-optimization` 定位订单列表切换筛选时的卡顿，优化后用相同数据量复测点击到列表绘制完成的耗时，并验证筛选结果。 |
| `design-to-code` | `$design-to-code` 根据我提供的设计稿还原订单页，复用项目组件，核对桌面布局和键盘交互。 |
| `api-integration` | `$api-integration` 按接口文档接入订单列表，核对页码和时间单位，分别报告 Mock 测试与真实联调状态。 |
| `e2e-testing` | `$e2e-testing` 用现有浏览器测试框架验证订单筛选、分页和失败重试，只运行本地测试环境。 |
| `release-check` | `$release-check` 检查当前候选版本发布到预发布环境的条件，区分失败和缺少证据，不执行部署。 |
| `release-notes` | `$release-notes` 比较 v1.4.0 和 v1.5.0，给商家写一份订单模块更新公告，列出需要调整的操作，只给草稿。 |
| `upskill` | `$upskill` 复盘当前项目的 AI 协作记录，找出反复纠正和手动重复的步骤，按返工成本列出改进建议，等我选定后再实施。 |

### 用 upskill 复盘项目协作

在目标项目中手动调用 `/upskill`（Claude Code）或 `$upskill`（Codex）。常规开发流程不会自动启动复盘。安装时保留整个 `upskill/` 目录，包括[会话来源与项目匹配规则](upskill/sources.md)和[会话阅读指引](upskill/reader-brief.md)。

1. **核对证据**。结合当前项目可用的历史会话、Git 提交、PR 和 CI 记录，统计反复追问、纠正、补救提交和失败运行。历史不完整时，报告会说明缺失来源和可核实的范围。
2. **选择改进项**。报告按返工成本排列编号建议，列出证据和实施规模，优先考虑已有工具、自动检查、钩子、脚本或文档约定。频繁执行且一直顺利的操作不计为返工。
3. **按编号实施**。例如回复“只实现第 2 项，验证正常情况和应拦截的情况”。后续复盘会对比实施前后的问题次数，评估改进是否有效。

**隐私与本地文件**。复盘会读取项目相关的历史会话。技能要求写入前脱敏，不向外部服务发送会话历史。工作文件保存在项目根目录的 `.upskill/`，通过 `.git/info/exclude` 排除，复盘笔记位于 `.upskill/notes.md`。

### 完整功能开发

```text
$frontend-ai-workflow 为订单列表增加状态筛选，切换状态时回到第一页。
读取项目约定，复用现有组件与请求层，按接口文档处理字段映射。
完成正常、空数据、失败与竞态场景的单测，并验证现有浏览器测试中的关键路径。
按验收条件汇总真实结果，连续实施并逐层验证，不提交或部署。
```

### 审查、治理与 Git

```text
$code-review 审查当前分支相对 main 的已提交改动，标出问题位置和证据，只做审查。
```

```text
$all-code-reviews-kills 扫描整个前端项目，按 P0–P3 生成 CODE_AUDIT.md，确认修复范围后再改代码。
```

```text
$git-commit 参考最近提交风格，为暂存区改动起草提交信息，暂不提交或推送。
```

```text
$git-handle 查明误删文件在工作区、暂存区和提交中的状态，给出只恢复该文件的方案，保留其他改动。
```

## 工作流回归验证

使用支持技能目录校验的 Claude Code（v2.1.233 及以上）时，在本仓库根目录运行 `claude plugin validate --strict .`。在目标项目验证时，将路径换成 `.claude/skills`。

在仓库根目录运行 `python -B -m unittest discover -s tests -v`。使用 Python 3.12+、PyYAML 和 Git，在临时目录中验证安装、备份、恢复、技能路由及 Git 审查范围，不会更新用户技能。TypeScript 场景使用本机 `tsc`，也可通过环境变量 `TSC_JS` 指定已安装的 `typescript/bin/tsc` 路径并用 Node 执行。缺少编译器时该场景显示跳过。

## 审查参考资料

- [通用前端审查清单](code-review/references/frontend-checklist.md) 涵盖 Angular、Svelte、JavaScript、安全、合规和性能。
- 专项指南包括 [React 19](code-review/references/react-review.md)、[Vue 3](code-review/references/vue-review.md)、[TypeScript](code-review/references/typescript-review.md) 和 [CSS / Less / Sass](code-review/references/css-review.md)。
- [全量扫描手册](all-code-reviews-kills/references/legacy-scan-playbook.md) 和[分级修复手册](all-code-reviews-kills/references/remediation-playbook.md) 说明范围、统计、分批验证与回滚方法。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)。
