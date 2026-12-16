---
name: code-review
description: 校验前端代码是否合规合法。覆盖 React 19、Vue 3、Angular 17+、Svelte 5、TypeScript/JavaScript、CSS/Less/Sass、NestJS、Flutter/Dart 前端生态，审查代码规范、安全漏洞（XSS/CSRF/密钥泄漏/依赖漏洞）、合法性（许可证、资源版权、隐私合规）、性能与质量反模式。当被要求 review PR、审查代码变更、代码合规检查、安全审计、性能审查、建立团队审查标准时使用。
---

# Code Review Skill（前端合规审查）

按实际变更范围核对代码规范、安全、合规性与性能，提供有依据的改进建议和合入结论。

## When to Use This Skill

- 审查 pull request 与代码变更（PR review、code review）
- 上线前的合规合法检查（许可证、版权、隐私、安全）
- 建立团队代码审查标准与 checklist
- 安全审计、性能审查、架构审查
- 指导初级开发者、降低评审周期时间

## 硬性安全规则

1. **只读审查**。仅审查时保持工作区、暂存区和提交历史原状，不自动修复、生成报告文件或提交。已授权修复时限于指定范围，修复后重新检查。
2. **🔴 must-fix 级问题必须上报**：许可证传染冲突、密钥泄漏、隐私违规（未告知的个人信息采集）发现即停止并报告，等待用户决定。
3. **Git 是事实来源**：改动范围、历史归属以 `git log` / `git diff` 为准，不依赖记忆。
4. **只报告本次变更新引入的问题**：存量问题单独标注为"遗留问题"，不与本次作者混淆。
5. **区分事实/推断/需确认**：报告中明确标注证据来源，无法验证的结论标注"推断"。

## Review Process

### Phase 1: Context Gathering（收集上下文）

在仓库根目录用 `git status --short --branch --untracked-files=all` 和适用的提交历史确认现状，根据用户指定的对象选择比较方式。记录起点、终点、文件清单与排除项。

可在目标仓库运行 `python <技能目录>/scripts/review_scope.py` 获取[只读文件清单](scripts/review_scope.py)。需要分支提交时追加 `--base <实际基线>`。输出按来源分组，按任务选取并核对具体差异。脚本失败时按下表手动核对。

| 目标 | 必查内容 |
| --- | --- |
| 本次开发或尚未提交的改动 | `git diff --` 看未暂存，`git diff --cached --` 看已暂存，`git ls-files --others --exclude-standard` 列出未跟踪文件，逐个读取相关新文件 |
| 仅暂存区 | `git diff --cached --`，用 `git show :路径` 核对暂存版本，同文件的后续编辑不纳入 |
| 仅 PR 或分支的已提交改动 | 确认实际基线及目标提交，运行 `git diff <base>...HEAD --`，用 `git show HEAD:路径` 读取对应版本。远端 PR 头与本地 HEAD 不同则换用实际目标提交 |
| 已提交和未提交都要审查 | 合并上述两类范围，注明各自来源，按最终状态复核，避免重复报告或报告已撤回的问题 |
| 整个项目的存量问题 | 使用 `all-code-reviews-kills` 的全量流程，保持用户要求的只读或修复范围 |

开发中途已有提交时，对照任务起点补查本次提交。基线缺失或命令失败时说明缺口，不能用空的分支差异判定工作区无改动。对照开发前记录区分用户原有改动，混合文件按变更块归因。审查被删除、重命名和部分暂存的文件时分别核对旧版、索引和最终内容。无 Git 时按提供的文件或补丁说明可验证范围。

- 读取 PR 描述与关联 issue - 理解业务需求
- 检查 PR 规模 - diff 超过 400 行时建议拆分
- 检查 CI 状态 - 测试是否通过
- 读取 `package.json` 与 lockfile - 确认框架版本与依赖清单（审查依据，如 React 19 / Vue 3 / Angular 17+）

**检测项目 ESLint 规范文件（存在则必须读取并纳入校验）：**

用 Glob 查找以下任一配置文件：

```
eslint.config.{js,mjs,cjs,ts,mts,cts}   # ESLint 9+ 扁平配置
.eslintrc.{js,cjs,json,yaml,yml}         # 旧版配置
.eslintrc
package.json 中的 "eslintConfig" 字段    # 内嵌配置
```

- 找到后读取配置，提取项目自定义规则（`rules` 中 `error`/`warn` 级别项、`extends` 继承的规范集如 airbnb/standard/react/vue/plugin:recommendation）
- 项目规范优先于通用清单：配置中 `error` 级规则违反 → 报告为 **🔴 [must-fix]**；`warn` 级 → **🟡 [important]**
- 记录配置继承的预设（如 `eslint:recommended`、`plugin:vue/vue3-recommended`、`@typescript-eslint/recommended`），审查时一并核对这些预设的典型规则
- 若无任何 ESLint 配置文件：在报告中注明"项目未配置 ESLint"，通用规则清单照常执行，并建议项目初始化 ESLint
- Stylelint / tsconfig 同理：存在则读取其对等规则作为审查基线

### Phase 2: 运行机械检查（先跑工具，再看代码）

按目标包配置使用已安装的类型检查、ESLint、Stylelint 和测试工具。先读脚本和钩子，禁用自动修复。使用现有检查结果前核对版本和范围。仅审查暂存区或 PR 且工作区内容不同时，优先用对应版本的 CI 或隔离验证，避免归错版本。缺少工具、权限或对应证据时标明未验证，勿自动安装依赖或改动用户的 Git 状态。

工具输出是客观证据；工具未覆盖的维度（架构、安全逻辑、合法性）靠人工审查。

**ESLint 校验结果处理：**

- eslint 输出中 `error` 级问题 → 逐条列入报告 🔴 [must-fix]，附文件:行号与规则名
- `warn` 级问题 → 列入 🟡 [important]
- eslint 无法运行（依赖未安装等）→ 报告注明"ESLint 未能执行，规范校验仅基于人工审查"，不得跳过不提

**Stylelint 校验结果处理（与 ESLint 对称）：**

- stylelint `error` 级问题 → 🔴 [must-fix]；`warning` 级 → 🟡 [important]
- 项目无 Stylelint 配置或无法运行 → 报告注明"Stylelint 未配置/未能执行"，样式规范校验基于人工审查（参考 css-review.md）

### Phase 3: High-Level Review（整体评审）

1. **架构与设计** - 方案是否匹配问题规模：耦合/内聚、反模式、是否重复造轮子（先搜共享模块已有工具再接受新代码）
2. **性能评估** - 是否有性能隐患：算法复杂度、N+1 请求、内存泄漏
3. **文件组织** - 新文件是否放对位置
4. **测试策略** - 边界情况是否有测试覆盖

### Phase 4: Line-by-Line Review（逐行审查）

按五个维度审查选定范围内的每个文件，包含适用的未跟踪新文件。详见[通用审查清单](references/frontend-checklist.md)。

| 维度 | 审查重点 |
| --- | --- |
| 逻辑正确性 | 边界条件、空值检查、竞态条件 |
| 安全 | XSS 注入面（`v-html` / `dangerouslySetInnerHTML`）、eval、密钥硬编码、open redirect、postMessage 无 origin 校验 |
| 合法性 | 依赖许可证（GPL/AGPL 传染）、字体图片等资源版权、隐私合规（埋点/个人信息采集是否有告知）、第三方 SDK 授权 |
| 性能 | bundle 体积、全量引入、阻塞渲染、懒加载、重渲染 |
| 可维护性 | 命名清晰、单一职责、必要注释、复用已有工具 |

### Phase 5: Summary & Decision（结论与决策）

按严重程度分级输出，每条发现必须包含：位置（文件:行号）、证据（代码片段）、原因（为什么有问题）、建议（怎么改）：

```
## 审查结论：✅ 通过 / 💬 建议改进 / 🔄 需修改（N 个 must-fix）

### 🔴 [must-fix] <问题标题>
- 位置：src/xx.vue:42
- 证据：`<div v-html="userInput">`
- 原因：用户输入直接渲染，存在 XSS
- 建议：改用文本插值或 sanitize 白名单过滤

### 🟡 [important] / 🟢 [nit] / 💡 [suggestion] ...
```

- ✅ 通过：无 🔴 且 🟡 可接受
- 💬 建议改进：有 🟡，作者自行决定
- 🔄 需修改：存在 🔴 must-fix，必须处理后重审
- 报告中同时说明做得好的地方（🎉 praise）

## Review Techniques

### Technique 1: Checklist 方法

按 [references/frontend-checklist.md](references/frontend-checklist.md) 逐项核对，保证每次审查口径一致。

### Technique 2: 提问式反馈

用提问代替断言，促进作者思考：

```
❌ "列表为空时这里会崩溃。"
✅ "当 items 是空数组时，这里预期行为是什么？"

❌ "这里需要错误处理。"
✅ "API 请求失败时，用户会看到什么？"
```

### Technique 3: 建议，而非命令

用协作式语言表达意见：

```
❌ "你必须改成 async/await"
✅ "建议：async/await 可能提升可读性，你觉得呢？"

❌ "把这段抽成函数"
✅ "这段逻辑出现在 3 处，是否考虑提取？"
```

### Technique 4: 区分严重程度

用标签标注优先级：

- 🔴 `[must-fix]` - 合并前必须修复
- 🟡 `[important]` - 应当修复，有异议可讨论
- 🟢 `[nit]` - 锦上添花，不阻塞
- 💡 `[suggestion]` - 可考虑的替代方案
- 📚 `[education]` - 知识分享型评论，无需操作
- 🎉 `[praise]` - 做得好，继续保持

严重度分级：🔴 / 🟡 / 🟢 是本技能全部指南统一使用的三级严重度——🔴 阻塞合并，🟡 应当处理，🟢 可选。其余标记（💡 / 📚 / 🎉）为非阻塞的评注。

### 反馈通用原则

- 每条反馈解释"为什么"，而非只下结论；给建议时尽量附示例 diff
- 🔴 = 合规合法红线，必须改；🟡 = 建议改；🟢 = 可选优化
- 只读请求到报告为止。已授权修复时先复现再修复，重跑原失败检查及受影响的最终检查，更新审查结论。修复授权不包含暂存、提交或推送。

## 资源

在 Claude Code 中可用 `Read`、`Grep`、`Glob` 查阅代码，用 `Bash` 核对 Git 差异和执行检查，需要核实公开资料时使用 `WebFetch`。

按需加载对应指南（审查到哪个框架读哪个，不要全部预加载）：

- `references/frontend-checklist.md`：通用审查清单（Angular / Svelte / CSS / 安全审计 / 合法性合规 / 性能）。审查 Phase 4 时读取。
- `references/vue-review.md`：Vue 3 专项——响应性系统、Props/Emits、Watchers、Composables、3.4+/3.5 新特性。审查 .vue 文件时读取。
- `references/typescript-review.md`：TypeScript 专项——类型系统、泛型、条件类型、strict 模式、async/await 模式、API 边界。审查 .ts/.tsx 文件时读取。
- `references/react-review.md`：React 19 专项——组件设计、Hooks 规则、状态与数据获取、性能、React 19 新特性。审查 React 组件时读取。
- `references/css-review.md`：CSS / Less / Sass 专项——选择器与优先级、Flex/Grid 布局、响应式适配、Sass/Less 工程化、CSS 变量、性能、可访问性（a11y）、样式泄漏。审查样式文件时读取。
