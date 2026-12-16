# 前端审查详细规则（通用与跨框架）

本文件只保留**跨框架通用规则**与**无专项指南的框架**（Angular / Svelte）。React / Vue / TypeScript / CSS 已有专项指南，按需加载：

- React → `react-review.md`
- Vue 3 → `vue-review.md`
- TypeScript → `typescript-review.md`
- CSS / Less / Sass → `css-review.md`

严重度标签体系（与 SKILL.md 一致）：🔴 [must-fix] 阻塞合并；🟡 [important] 应当修复；🟢 [nit] 可选优化。

## 目录

1. Angular 17+
2. Svelte 5
3. JavaScript 通用（非 TS 特有）
4. 安全审计规则（跨框架）
5. 合法性合规规则
6. 性能审查规则（跨框架）
7. 国际化与错误处理（跨框架）

## 1. Angular 17+

- 🟡 [important] 订阅未 `takeUntilDestroyed` / `unsubscribe` → 内存泄漏
- 🟡 [important] 模板内调用复杂方法（每变更检测都执行）；应移到 computed / pipe
- 🟡 [important] 未用 OnPush 变更检测策略且组件重
- 🔴 [must-fix] `bypassSecurityTrustHtml` 包裹用户输入 → XSS
- 🟡 [important] 服务中直接操作 DOM 而非 Renderer2 / 指令
- 🟢 [nit] 未用 standalone 组件（仍声明 NgModule）
- 🟡 [important] 在 `ngOnInit` 之前访问 `@Input` 值（构造函数阶段未就绪）
- 🟡 [important] 效果信号（effect）中修改信号造成循环（信号写必须解决依赖）
- 🟢 [nit] 注入函数 `inject()` 与构造函数注入风格混用（团队统一）

## 2. Svelte 5

- 🟡 [important] `$effect` 中写响应式状态造成级联更新；应拆分 derived
- 🟡 [important] 解构 props 失去响应性（应用 `$derived` / 直接访问 props.x）
- 🟡 [important] 大量 `on:click` 内联逻辑（应提为函数）
- 🟢 [nit] 未用 runes（`$state`/`$derived`）而混用旧 `$:` 语法（团队一致性）

## 3. JavaScript 通用（非 TS 特有）

- 🔴 [must-fix] `eval` / `new Function` 执行动态代码
- 🔴 [must-fix] 源码中硬编码密钥、token、密码、内网地址
- 🟡 [important] `catch (e) {}` 空 catch 吞错误
- 🟡 [important] `==` 宽松比较（团队禁则）
- 🟡 [important] 浮点数直接比较（`0.1 + 0.2 === 0.3` 为 false）；用整数分或误差容忍
- 🟡 [important] `parseInt` 无 radix 参数（旧引擎 `"08"` 解析为 0）；或 `Number()` 与 `parseInt` 混用
- 🟢 [nit] `Array.prototype.sort` 无比较函数排序数字（默认字典序 `[1, 10, 2]`）
- 🟡 [important] 日期处理手写字符串拼接（时区/闰年陷阱）；用 dayjs/date-fns

##  4. 安全审计规则（跨框架）

| 项 | 规则 |
| --- | --- |
| XSS | 用户输入禁直接进 `v-html` / `dangerouslySetInnerHTML` / `innerHTML` / `bypassSecurityTrustHtml` |
| eval | 禁 `eval`、`new Function`、`setTimeout("code")` 字符串形式 |
| 密钥 | 仓库/前端代码禁出现密钥；前端无法保管秘密，AK 类必须走后端代理 |
| open redirect | `window.location = userInput` / `router.push(untrustedUrl)` 校验白名单 |
| postMessage | 接收方校验 `event.origin`；发送方指定 targetOrigin，禁 `*` |
| CSRF | 状态变更请求带 CSRF token 或 same-site cookie |
| 存储敏感数据 | token 禁 localStorage（XSS 可窃取）；必须用时改 httpOnly cookie |
| 依赖漏洞 | `npm audit` high/critical 逐条确认是否影响本应用 |
| 子资源完整性 | CDN 脚本加 `integrity` + `crossorigin` |
| URL 注入 | 禁拼接 `mailto:`/`href` 未编码的用户输入；`encodeURIComponent` |
| ReDoS | 用户输入进正则前转义；避免嵌套量词 `(.*)*` 等灾难回溯模式 |
| 原型污染 | `JSON.parse` 后直接递归合并到对象（`__proto__` 注入）；用 `Object.create(null)` 或白名单拷贝 |
| 路径遍历 | 文件名/路径拼接用户输入（`../../etc/passwd`）；服务端必须校验，前端不拼接路径 |
| 敏感 URL 参数 | token/身份证号放 query（会进浏览器历史、Referer、日志）；改 POST body 或 header |
| CSP | 未配置或 `unsafe-inline`/`unsafe-eval` 放开（配合 CSP 报告收集违规） |

## 5. 合法性合规规则

| 项 | 规则 |
| --- | --- |
| 许可证传染 | 闭源/商业项目引入 GPL/AGPL/SSPL 依赖 = 🔴 [must-fix]；MIT/Apache/BSD 可用但保留版权声明 |
| 资源版权 | 仓库内字体、图片、图标、音乐来源不明 = 🟡 [important] 需提供授权凭证；商用字体（如微软雅黑）禁直接打包，思源系列等可分发字体需保留许可 |
| 破解素材 | 引用带水印/破解/未授权的资源 = 🔴 [must-fix] |
| 隐私合规 | 采集手机号/位置/设备信息但无隐私政策与授权弹窗 = 🔴 [must-fix]（中国个保法/GDPR） |
| 埋点 | 上报个人信息字段（设备号、IP+位置）需最小必要；未脱敏 = 🟡 [important] |
| 第三方 SDK | 引入未备案/未授权 SDK = 🟡 [important] 需确认条款；SDK 自动采集个人信息同隐私合规 |
| 爬虫/接口 | 调用未公开授权的第三方接口或爬取受保护内容 = 🔴 [must-fix] |
| 免责声明 | 医疗/金融类页面缺风险提示 = 🟡 [important]（视地区法规） |

## 6. 性能审查规则（跨框架）

- 🟡 [important] 全量引入可按需引入的库（lodash → lodash-es 按函数；dayjs locale 全量）
- 🟡 [important] 首屏同步加载非关键资源（图表库、编辑器应 dynamic import）
- 🟡 [important] 图片未压缩/未懒加载（`loading="lazy"`）；banner 用 WebP/AVIF
- 🟢 [nit] 字体文件未用 `font-display: swap` 或 subset
- 🟡 [important] 列表渲染 > 1000 条无虚拟滚动
- 🟡 [important] 组件频繁全量重渲染（缺 memo/computed 边界）
- 🟢 [nit] `console.log` 残留生产代码
- 🟡 [important] 未压缩的大 JSON（> 500KB）同步加载；延迟加载或服务端分页

## 7. 国际化与错误处理（跨框架）

- 🟡 [important] 硬编码中文/英文字符串未走 i18n（多语言产品必须 t() / i18n key）
- 🟡 [important] 日期/货币/数字格式未本地化（`toLocaleString` 缺 locale 参数）
- 🟡 [important] 全局错误处理缺失：`window.onerror` / `unhandledrejection` 未上报，线上白屏无从排查
- 🟢 [nit] 错误提示直接暴露技术细节（堆栈/SQL）给用户；应展示友好文案+上报详情
- 🟡 [important] 请求失败无用户反馈（静默失败）；loading / error / empty 三态缺失
