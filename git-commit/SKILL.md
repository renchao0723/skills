---
name: git-commit
description: 起草清晰简洁的 git commit message，匹配仓库已有风格。当被要求提交更改、准备 commit 或起草 commit message 时使用。
---

allowedTools:
- read_file
- grep_search
- glob
- run_shell_command

# Commit Message

通过分析 diff 并匹配仓库已有风格，生成高质量的 git commit message。

## 工作流程

### 1. 收集上下文

运行以下命令（合并为一次调用以节省步骤）：

```bash
git status && git diff HEAD && git log --oneline -n 20
```

- `git status` - 区分请求的更改与预先存在的工作；检测 detached HEAD、进行中的 merge/rebase/cherry-pick
- `git diff HEAD` - 查看跟踪文件的所有更改；当只关注已暂存的更改时使用 `git diff --staged`
- `git log --oneline -n 20` - 学习仓库的 commit message 风格（subject 格式、scope 前缀、详细程度、签名行、时态等）
- 注意当前分支名 - 通常暗示更改的目的

对于未跟踪文件，直接打开并阅读每个文件后再判断（它们不会出现在 `git diff` 中）。

### 2. 选择性暂存

- 只暂存属于请求更改的路径
- 对每个文件使用针对性的 `git add <path>` - 当存在无关更改时，禁止使用 `git add -A` 或 `git add .`
- 绝不暂存未审查内容的文件
- **绝不暂存密钥文件**（`.env`、私钥、凭证、token 文件）- 警告用户并排除
- 排除构建产物、调试临时文件和无关更改
- 提交前用 `git diff --cached --name-status` 验证 - 取消暂存不属于本次提交的内容

### 3. 起草 Message

**核心原则：聚焦"为什么"而非"做了什么"。**

- **Subject 行**：简洁、清晰、单行
- **Body**（当更改需要解释时）：与 subject 之间空一行
- **匹配仓库风格**：采用与 `git log` 中已有 commit 相同的格式、scope 前缀和时态
- 多行 message 优先使用重复的内联 `-m` 标志：`git commit -m "subject" -m "body"`

**Message 质量检查清单：**

- 描述动机，而非仅仅描述操作
- Subject 中无不必要的细节
- 当 subject 单独不够时，body 解释上下文

### 4. 提交

- 使用完整 message 创建 commit
- 如果没有暂存内容或无需提交，跳过并报告 - 绝不使用 `--allow-empty`
- 提交后用 `git status` 确认成功
- 如果 commit 失败，未经询问不得自行解决

## 安全规则（硬约束）

| 规则 | 详情 |
| --- | --- |
| 禁止 `--amend` | 除非用户明确要求修改上一次 commit |
| 禁止 `--no-verify` | 绝不绕过 git hooks |
| 禁止提交密钥 | 绝不暂存 `.env`、私钥、凭证、token 文件 |
| 禁止自动推送 | 未经用户明确请求，绝不推送到远程 |
| 报告异常状态 | 遇到 detached HEAD、进行中的 merge/rebase/cherry-pick 时停止并报告 |

## 归属标注

- 系统可能在 bash shell 上使用内联 `-m` message 时自动追加 `Co-authored-by` trailer
- 当用户请求额外的 co-author 时，使用非内联 message 形式（heredoc 或 `git commit -F -`），避免自动追加干扰
- 提交后用 `git log -1 --format=%B` 验证所有请求的 trailer 是否实际落地

## Git 作为事实来源

- 对于历史、近期更改、谁改了什么，`git log` / `git blame` 是权威的 - 运行命令，不要依赖记忆
- 对于调试解决方案，修复在代码中，commit message 包含上下文
