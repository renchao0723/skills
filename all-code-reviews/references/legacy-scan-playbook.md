# 存量代码全量扫描手册

执行 Step 2 时使用。目标：用最少的机械动作，把全库问题定位到「文件 + 行号 + 级别」，为分级复核提供客观数据。

## 目录

1. 扫描范围与排除项
2. 工具扫描（ESLint / TSC / Stylelint / Audit）
3. 高危模式定向 grep 清单
4. 统计口径与热点排行
5. 扫描结果记录格式

## 1. 扫描范围与排除项

**必须排除**（否则数据失真、耗时爆炸）：

```
node_modules/  dist/  build/  out/  .next/  .nuxt/  coverage/
public/vendor/  *.min.js  *.bundle.js  pnpm-lock.yaml  package-lock.json
```

- 用 `git ls-files` 作为权威文件清单（自动排除未跟踪与 gitignore 内容）：

```bash
git ls-files '*.ts' '*.tsx' '*.js' '*.jsx' '*.vue' '*.css' '*.scss' '*.less' | Measure-Object -Line
```

- 只扫**源码目录**（`src/`、`app/`、`pages/`、`components/`）；配置文件单独看
- 记录：源码文件总数、总行数、最大文件 TOP 5（超 800 行的文件本身是 P2 项）

## 2. 工具扫描

存在配置才跑，没配置的记录为「未配置」：

```bash
# 全量 lint，输出 JSON 便于统计（也可加 -f unix 便于阅读）
npx eslint . --no-fix -f json -o eslint-report.json

# 只看错误数（快速判断严重度）
npx eslint . --no-fix --quiet -f stylish

# 类型检查
npx tsc --noEmit

# 样式
npx stylelint "src/**/*.{css,scss,less}" -f json -o stylelint-report.json

# 依赖漏洞
npm audit --json > audit-report.json
```

处理要点：

- ESLint `error` 级 → 初步记 P1；`warning` → P2（后续按上下文复核调整）
- `npm audit` 只看 `high` / `critical`，且要判断该依赖是否真的进入构建产物（devDependencies 且未被打包的影响较低）
- 工具输出量过大时，先按规则维度聚合（例如「no-explicit-any 共 143 处」），再逐条落到文件

## 3. 高危模式定向 grep 清单

用 Grep 工具分组执行，每组记录命中文件与行号。**这是存量治理最有效的一步**——工具查不出的历史问题多数藏在这里。

### P0：安全与合规红线

| 搜索模式 | 风险 | 说明 |
| --- | --- | --- |
| `(AKIA\|ghp_\|glpat-\|sk-\|xox[baprs]-)` | 密钥硬编码 | AWS/GitHub/GitLab/OpenAI/Slack token |
| `-----BEGIN .*PRIVATE KEY-----` | 私钥入库 | 立即上报 |
| `password\s*[:=]\s*['"][^'"]{4,}` | 明文密码 | 排除测试 fixture 后确认 |
| `(mongodb\|mysql\|postgres\|redis)://[^:]+:[^@]+@` | 连接串带密码 | 数据库凭证 |
| `dangerouslySetInnerHTML` | XSS 面 | 逐个确认是否接用户输入 |
| `v-html` | XSS 面 | 同上；查数据来源 |
| `bypassSecurityTrust` | Angular XSS 面 | 同上 |
| `innerHTML\s*=` | XSS 面 | 检查右侧是否拼接变量 |
| `eval\(|new Function\(` | 动态执行 | 一律 P0 复核 |
| `http://(?!localhost\|127\.0\.0\.1)` | 明文传输 | 生产代码中的 http 接口 |
| `localStorage\.setItem\([^)]*token` | 凭证泄漏面 | token 存 localStorage |
| `postMessage\([^,]*,\s*['"]\*['"]` | 消息越权 | targetOrigin 为 * |

### P1：明确缺陷与废弃用法

| 搜索模式 | 风险 |
| --- | --- |
| `@ts-ignore|@ts-nocheck` | 类型系统被绕过 |
| `as any|: any\b` | 类型安全缺口（统计密度） |
| `catch\s*\([^)]*\)\s*\{\s*\}` | 空 catch 吞错 |
| `\.then\(` 嵌套 | 异步错误链断裂（人工确认） |
| `addEventListener` 无对应 `removeEventListener` | 监听泄漏（按文件对比计数） |
| `setInterval` 无 `clearInterval` | 定时器泄漏（按文件对比计数） |
| `Vue\.set|Vue\.delete|\$on\(|\$off\(|beforeDestroy|destroyed\(` | Vue 2 残留 API |
| `componentWillMount|componentWillReceiveProps` | React 废弃生命周期 |
| `subscribe\(` 无 `unsubscribe|takeUntil` | RxJS 泄漏（Angular） |
| `(密码|passwd|pwd).*['"]\s*\+` | 日志/拼接敏感信息 |

### P2：规范与可维护性

| 搜索模式 | 说明 |
| --- | --- |
| `console\.(log|debug|info)` | 生产残留（统计总数与文件分布） |
| `TODO|FIXME|HACK|XXX` | 技术债标记（按数量排热点） |
| `eslint-disable` | 规则绕过（统计并抽样看是否有理由注释） |
| `!important` | 样式暴力覆盖（按文件计数，>3 记 P2） |
| `z-index:\s*\d{3,}` | 层级魔法数字 |
| `#[0-9a-fA-F]{3,6}` 在 CSS 中重复 | 颜色未令牌化（需聚合统计） |
| `import .* from ['"]lodash['"]` | 全量引入 |
| `debugger` | 调试残留（P1 优先） |

### P3：一致性

| 搜索模式 | 说明 |
| --- | --- |
| `\.jsx?$` 与 `\.tsx?$` 混杂 | 语言不统一 |
| 组件文件命名大小写不一致 | 命名规范 |
| 同一目录多种导出风格 | default / named 混用 |

## 4. 统计口径与热点排行

- **问题密度** = 该文件问题数 ÷ 该文件行数 × 1000（每千行问题数），比绝对数量更能定位烂文件
- **热点文件 TOP 10** 按密度排序，同时列出绝对数
- **按模块聚合**：`src/views/` vs `src/components/` vs `src/utils/` 各多少问题，用于判断是「全局规范缺失」还是「某模块腐烂」
- 记录扫描时间与 git commit，便于后续对比是否恶化

## 5. 扫描结果记录格式

扫描阶段只产出数据文件，不产出结论。建议中间产物：

```
audit/
├── eslint-report.json
├── stylelint-report.json
├── audit-report.json
├── grep-findings.md      # 高危模式命中清单（模式 / 文件:行 / 级别初判）
└── stats.md              # 文件数、行数、热点排行
```

`grep-findings.md` 每条格式：

```
- [P0] 密钥硬编码 | src/config/api.ts:12 | 命中: sk-xxxx | 初判: 需确认是否真实密钥
```

这些中间产物是 Step 3 分级复核的输入，也是最终报告的证据来源。不要把 audit/ 目录提交进仓库（提醒用户加 .gitignore）。