# 前端开发 Skills

这里收录了 5 个面向 AI 编程助手的技能，覆盖前端功能开发、单元测试、代码审查和日常 Git 操作。每个技能都可以单独使用，点击技能名即可查看对应的 `SKILL.md`。

## 按任务选择技能

| 你要做什么 | 技能 | 预期结果 |
| --- | --- | --- |
| 开发页面或业务功能 | [frontend-ai-workflow](frontend-ai-workflow/SKILL.md) | 按类型、API、业务逻辑、UI 和测试分层实现，逐层验证，最后生成测试报告 |
| 判断一个 PR 能否合入 | [code-review](code-review/SKILL.md) | 默认只读审查本次变更，列出问题位置、证据、修复建议和合入结论 |
| 盘点整个项目的历史问题 | [all-code-reviews-kills](all-code-reviews/SKILL.md) | 按 P0–P3 列出问题和修复计划，确认范围后分批修复、验证 |
| 起草提交信息或提交改动 | [git-commit](git-commit/SKILL.md) | 结合实际差异和近期提交风格说明改动原因，按要求选择文件并提交 |
| 撤销合并、恢复误删代码或处理冲突 | [git-handle](git-handle/SKILL.md) | 检查分支和工作区状态，给出操作方案，在可能丢失改动前备份并请求确认 |

## 快速开始

下面以 PR 审查为例，介绍如何在 Codex CLI 或 IDE 扩展中使用技能。

1. 将本仓库的整个 `code-review/` 目录复制到目标项目的 `.agents/skills/` 下，保留 `references/` 中的审查指南。要在多个项目中使用，也可以复制到用户目录 `~/.agents/skills/`。
2. 在目标项目中切换到待审查的分支，打开 Codex 并输入 `/skills`。如果列表中没有 `code-review`，检查所选安装目录下是否有 `code-review/SKILL.md`，然后重启 Codex。
3. 在对话里发送下面的提示词，将 `main` 换成该 PR 的目标分支。

```text
$code-review 审查当前分支相对 main 的已提交改动。重点检查订单列表的请求竞态和错误处理。
请标出文件、行号和触发条件，把历史问题单独列出，最后说明哪些问题会阻塞合并。只做审查。
```

其他技能也可以按相同方式安装。**全量审查的源目录是 `all-code-reviews/`，调用名是 `$all-code-reviews-kills`**。建议将它与 `code-review/` 放在同一级目录，方便复用框架和样式审查指南。

## 更多使用示例

### 开发功能并验证

```text
$frontend-ai-workflow 为订单列表增加按状态筛选的功能，切换状态时回到第一页。
先读取项目约定，确认接口参数和验收条件，再分层实现。测试要覆盖正常返回、空列表和请求失败，
并根据实际运行结果报告失败用例和覆盖率。
```

该工作流会先检查项目的 `AGENTS.md`、`.cursorrules` 或 `.cursor/rules/`，以及现有测试配置。如果项目还没有单元测试环境，会先列出需要添加的依赖和配置，确认后再修改。

### 盘点存量代码

```text
$all-code-reviews-kills 扫描整个前端项目，将问题按 P0–P3 写入 CODE_AUDIT.md。
列出问题集中的文件、分批修复顺序和每批的验证方法。先交付清单，等我确认后再改业务代码。
```

### 起草提交信息

```text
$git-commit 只根据暂存区的改动，参考最近的提交风格起草一条提交信息。
说明为什么要改，不要暂存其他文件，也不要执行提交或推送。
```

### 找回误删的文件

```text
$git-handle 我误删了 src/views/Orders.vue，工作区还有其他未提交的改动。
请先查明文件在工作区、暂存区和最近一次提交中的状态，再给出只恢复这个文件的方案。
```

## 审查参考资料

- [通用前端审查清单](code-review/references/frontend-checklist.md) 涵盖 Angular、Svelte、JavaScript、安全、合规和性能。
- 专项指南包括 [React 19](code-review/references/react-review.md)、[Vue 3](code-review/references/vue-review.md)、[TypeScript](code-review/references/typescript-review.md) 和 [CSS / Less / Sass](code-review/references/css-review.md)。
- [全量扫描手册](all-code-reviews/references/legacy-scan-playbook.md) 说明如何确定扫描范围和统计问题，[分级修复手册](all-code-reviews/references/remediation-playbook.md) 说明如何划分批次、验证和回滚。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)。
