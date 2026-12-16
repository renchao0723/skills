---
name: git-handle
description: 快速执行常用 Git 操作，覆盖撤销合并、revert 回退版本、撤销提交、暂存与恢复、分支操作、冲突处理等日常场景。当用户要求撤销合并、回退到上一个版本、撤销 commit、找回误删代码、stash 暂存、cherry-pick、解决冲突、整理提交历史等 Git 操作时使用。含硬性安全规则：破坏性操作前先确认、禁止 force push 未经确认、高危操作先备份。
---

# Git Handle Skill（Git 操作与恢复）

先诊断当前 Git 状态，选择影响范围有限的操作，并验证最终结果。

## When to Use This Skill

- 撤销合并或提交、恢复文件、stash、cherry-pick 或处理冲突。
- 创建或切换分支，或评估整理提交历史的影响。

## 硬性安全规则

仅询问原因、方案或预览时保持只读。仅执行用户指定的 Git 操作，授权开发、治理或修复不包含分支切换、暂存、提交、打标签、推送、合并或部署。先分别核对工作区、暂存区和未跟踪文件。保留无关内容，记录 HEAD 无法备份未提交改动。明确要求起草、暂存或提交时按 `git-commit` 的范围执行。

1. **破坏性操作必须先确认**：`reset --hard`、`rebase`、`push --force`、`clean`、`checkout -- .` 等会丢失代码的操作，执行前必须向用户展示影响范围并获得确认。
2. **操作前先备份**：任何可能丢失提交的操作前，先记录当前 HEAD（`git rev-parse HEAD`）或创建备份分支 `git branch backup/$(date +%s)`，让操作可回退。
3. **禁止未确认的 force push**：`--force` / `--force-with-lease` 必须用户明确要求才能执行；推荐 `--force-with-lease`。
4. **Git 是事实来源**：当前状态、分支关系、提交历史一律以 git 命令实时输出为准，不凭记忆判断。
5. **未推送优先本地修复**：提交未推送时用 reset/rebase 整理；已推送则用 revert 生成新提交，不改写公共历史。
6. **冲突/异常即停**：操作中途出现冲突或意外状态，暂停并向用户报告，不擅自继续。

## Git Operations Process

### Phase 1: 诊断和决策

用 `git status`、`git log --oneline -5` 确认分支、工作区、暂存区和未跟踪文件，涉及找回操作时查 `git reflog -10`。核实提交是否已推送、历史能否改写及影响范围。

### Phase 2: 选择操作

按用户目标选择影响范围最小的操作。优先考虑 `revert` 保留历史。需要 `reset` 时优先考虑保留改动的 `--soft`，先备份再动手。

#### 1. 撤销合并（Undo Merge）

先用 `git log --oneline -5` + `git status` 确认合并状态：

- **合并后未产生新提交，仍在合并中**（想放弃）：
  ```bash
  git merge --abort        # 回到合并前状态
  ```
- **合并已提交但未推送**：
  ```bash
  git reset --hard ORIG_HEAD   # ORIG_HEAD 指向合并前的 HEAD；执行前需用户确认
  ```
  若 ORIG_HEAD 已被覆盖：`git reflog` 找到合并前的提交哈希，`git reset --hard <hash>`
- **合并已推送到远程**：不改写历史，用 revert：
  ```bash
  git revert -m 1 <merge-commit-hash>   # -m 1 保留主分支线
  ```
  注意：revert 合并后再次合并同一分支会被 git 认为已合并，需要时先 revert 那个 revert

#### 2. 回退版本（Revert / Reset）

先判断"回退后还要不要保留之后的提交"：

| 场景 | 命令 | 说明 |
| --- | --- | --- |
| 撤销某次提交，保留历史 | `git revert <hash>` | 生成反向新提交，最安全，适合已推送 |
| 回到上一版本，丢弃本地改动 | `git reset --hard HEAD~1` | 本地未推送时用；⚠️ 需确认 |
| 回到上一版本，保留改动在暂存区 | `git reset --soft HEAD~1` | 改 commit message 或重新提交 |
| 回到上一版本，保留改动在工作区 | `git reset --mixed HEAD~1` | 默认 reset 模式 |
| 回到某版本看看（不改变分支） | `git checkout <hash>` | detached HEAD，看完切回原分支 |
| 回退单个文件到某版本 | `git checkout <hash> -- <file>` | 只影响该文件 |

#### 3. 撤销提交（Undo Last Commit）

- **改一下重新提交（未推送）**：`git reset --soft HEAD~1` → 修改 → 重新 commit（避免用 `--amend`，保持线性历史习惯；用户明确要求 amend 时除外）
- **提交信息写错了（未推送）**：`git commit --amend -m "新信息"`（需用户明确同意 amend）
- **已推送的提交有问题**：`git revert HEAD` 生成反向提交

#### 4. 撤销暂存 / 恢复文件

- 撤销暂存（保留工作区改动）：`git restore --staged <file>` 或 `git reset HEAD <file>`
- 丢弃工作区改动（⚠️ 不可恢复，需确认）：`git restore <file>` 或 `git checkout -- <file>`
- 找回误删的文件：`git restore <file>`（未提交删除时）或 `git checkout HEAD -- <file>`
- 找回误删的提交：`git reflog` 找到哈希 → `git reset --hard <hash>` 或 `git branch <name> <hash>`

#### 5. 暂存与切换（Stash）

- 临时存起来切换分支：`git stash push -m "描述"`
- 带未跟踪文件一起存：`git stash -u`
- 恢复：`git stash pop`（弹出并删除）/ `git stash apply`（保留）
- 查看：`git stash list`
- 恢复指定一条：`git stash pop stash@{1}`

#### 6. 分支操作

- 新建并切换：`git switch -c <branch>`（替代旧的 `checkout -b`）
- 切换：`git switch <branch>`
- 删除本地分支：`git branch -d <branch>`（已合并）/ `-D`（强制，⚠️ 需确认）
- 删除远程分支：`git push origin --delete <branch>`（需确认）
- 重命名当前分支：`git branch -m <new-name>`
- 把某分支的某个提交拿过来：`git cherry-pick <hash>`

#### 7. 冲突处理

```bash
git status                 # 查看冲突文件（UU 标记）
git diff                   # 查看冲突内容
# 手动编辑解决 <<<<<<< ======= >>>>>>> 标记
git add <resolved-file>
git rebase --continue      # rebase 场景 / merge 场景则 git commit
```

- 中途想放弃：`git merge --abort` / `git rebase --abort`
- 用某一方的版本：`git checkout --ours <file>`（保留当前分支）/ `--theirs <file>`（采用对方）

#### 8. 整理提交历史（Rebase）

- 合并最近 N 个提交（未推送）：`git rebase -i HEAD~N`（交互式；非交互环境用 `git rebase -i` 的替代方案或说明限制）
- 中止：`git rebase --abort`；继续：`git rebase --continue`
- ⚠️ 已推送的分支禁用 rebase 改写历史（除非用户明确要求并知晓 force push 后果）

### Phase 3: 执行并验证

破坏性操作前展示具体命令、影响范围和预期结果并取得确认。操作后核对 `git status` 和 `git log --oneline -3`，报告实际结果。

## 资源

在 Claude Code 中可用 `Bash` 运行 Git 命令，用 `Read`、`Grep` 和 `Glob` 核对涉及的文件。
