# CSS / Less / Sass 审查指南

审查样式代码时按主题逐项核对。严重度标签：🔴 [must-fix] 阻塞合并；🟡 [important] 应当修复；🟢 [nit] 可选优化。

## 目录

1. 选择器与优先级
2. 布局（Flex / Grid / 定位）
3. 响应式与适配
4. 代码组织与可维护性
5. Less / Sass 工程化
6. CSS 变量与设计令牌
7. 性能
8. 可访问性（a11y）
9. 安全覆盖与泄漏
10. 现代特性与兼容
11. CSS-in-JS / Tailwind / 原子化 CSS
12. 常见审查资源

## 1. 选择器与优先级

- 🟡 [important] `!important` 滥用（同一文件 > 3 处即超标）；应通过提高特异性或调整层叠顺序解决
- 🟡 [important] 选择器嵌套过深（> 3 层），特异性虚高且脆弱；用 BEM 等命名约定替代
- 🟡 [important] ID 选择器用于样式（特异性过高难以覆盖）；ID 只用于锚点与 JS 钩子
- 🟡 [important] 行内样式 `style="..."` 覆盖组件样式（无法被媒体查询/伪类覆盖，优先级失控）
- 🟢 [nit] 通配符 `*` 与标签选择器用于非 reset 场景（性能与范围失控）
- 🟢 [nit] 属性选择器未加引号（`[data-id=foo]` 合法但可读性差）
- 🟡 [important] 选择器命名与 DOM 结构强耦合（`.header .nav li a`），结构调整即失效
- 🟢 [nit] 未用 `:is()` / `:where()` 简化选择器（`where` 特异性为 0，适合可被覆盖的默认样式）

## 2. 布局（Flex / Grid / 定位）

- 🟡 [important] flex 子项未处理 `min-width: auto` 导致内容溢出容器（`min-width: 0` 或 `overflow: hidden`）
- 🟡 [important] `flex: 1` 与 `flex: auto`（基准值不同）误用导致分配异常；理解 `flex-basis` 语义
- 🟡 [important] 未定义 `flex-direction` 依赖默认值（隐式行为，可读性差）
- 🟡 [important] Grid 布局中未定义 `grid-template-columns` 直接用 `span`（隐式列数不可控）
- 🟡 [important] 绝对定位元素未考虑父容器 `position` 上下文（相对意外的祖先定位）
- 🟢 [nit] 用 margin/padding 手动居中代替 flex/grid 对齐（`place-items: center`）
- 🟡 [important] 固定宽高（`width: 300px`）导致内容溢出或大量留白；优先 `min-width`/`max-width` 弹性布局
- 🟢 [nit] 未用 `gap` 控制间距而用 margin 手动计算（flex/grid 的 gap 更干净）
- 🟡 [important] 高度塌陷：子元素浮动后父容器未清除浮动（现代布局优先 flex/grid，无需浮动）

## 3. 响应式与适配

- 🟡 [important] 未设 viewport meta（移动端缩放异常）；`width=device-width, initial-scale=1`
- 🟡 [important] 断点未收敛为统一变量（多处硬编码 `@media (max-width: 768px)` 漂移）
- 🟡 [important] 媒体查询写死 px 而非跟随设计稿断点体系
- 🟢 [nit] 未用 `clamp()` / `min()` / `max()` 做流式尺寸（vw/vh 场景）
- 🟡 [important] 固定定位元素未考虑移动端安全区域（刘海屏 `env(safe-area-inset-*)`）
- 🟢 [nit] 横竖屏切换未适配（`@media (orientation: landscape)` 场景缺失）
- 🟡 [important] 隐藏元素用 `opacity: 0` / `visibility: hidden` 却仍占位或可交互（应 `display: none` 或 `pointer-events: none`）
- 🟢 [nit] rem/vw 方案未统一（团队应约定根字号与换算方式）

## 4. 代码组织与可维护性

- 🟡 [important] 魔法数字泛滥（`margin: 13px`、`color: #3a7bd5`）未提为变量
- 🟡 [important] 重复颜色/间距值未抽象（同色值出现 3 次以上应入变量表）
- 🟢 [nit] 死样式：选择器无对应 DOM 或被后续规则完全覆盖
- 🟢 [nit] 样式文件未按组件/页面拆分（单文件 > 500 行难维护）
- 🟢 [nit] 注释缺失：复杂 hack（如清除浮动、z-index 层级约定）无说明
- 🟡 [important] 选择器命名无语义（`.red`、`.big`）或过度具体（`.box1-left-top`）
- 🟢 [nit] CSS 文件中混用中文/英文注释不统一（团队约定）
- 🟢 [nit] 未用 Stylelint 等工具强制规范（应作为 CI 必备项）

## 5. Less / Sass 工程化

- 🟡 [important] `@import` 已废弃（Sass 用 `@use` / `@forward`；Less 用 `@import (reference)` 按需）
- 🟡 [important] 全局变量污染（Sass 模块化后 `@use` 仍依赖全局 `$var` 隐式可用）
- 🟡 [important] 嵌套超过 3 层（编译后选择器过长，特异性失控）
- 🟡 [important] `@extend` 滥用（生成冗长选择器组，且跨媒体查询失效）；优先 mixin 或占位符
- 🟢 [nit] mixin 与占位符选择型混乱：需要参数用 mixin，纯复用用 `%placeholder`
- 🟡 [important] Sass 中除法用 `/`（已废弃，用 `math.div()`）；Less 中用 `percentage()` 等函数未统一
- 🟢 [nit] 条件语句用 `@if` 编译期分支过多（应在 JS/构建层处理特性开关）
- 🟢 [nit] mixin 无默认参数或参数名无语义
- 🟡 [important] 循环生成选择器导致产物膨胀（`@each` 生成大量无用类）
- 🟢 [nit] 颜色函数用 `darken()`/`lighten()` 而非 `color.adjust()`（新 API 语义更明确）
- 🟢 [nit] 未利用 Sass 模块系统拆分（`@use 'src/variables' as *` 命名空间丢失）

## 6. CSS 变量与设计令牌

- 🟢 [nit] 未用 CSS 自定义属性（`--color-primary`）统一主题；仍用 Sass 变量双轨维护
- 🟡 [important] CSS 变量未提供 fallback（`var(--primary)` 在变量缺失时无值；应 `var(--primary, #1890ff)`）
- 🟢 [nit] CSS 变量作用域过宽（定义在 `:root` 但仅一处使用）；或过窄导致无法主题化
- 🟢 [nit] 主题切换方案未用 `data-theme` 属性 + 变量重定义（硬编码深色模式样式）
- 🟡 [important] 动态修改 CSS 变量触发全量重排（`document.documentElement.style.setProperty` 高频调用）
- 🟢 [nit] `@property`（CSS Houdini）未用于需要动画的自定义属性（默认不插值）

## 7. 性能

- 🟡 [important] `@import` 链式引入 CSS 文件（串行加载阻塞渲染）；构建时合并
- 🟡 [important] 触发重排的属性（`top`/`left`/`width`/`height`）用于动画；应改 `transform`/`opacity`（GPU 合成）
- 🟡 [important] 动画未用 `will-change` 且性能敏感（滚动卡顿场景）；但 `will-change` 滥用也耗显存
- 🟢 [nit] 通配选择器 `*` + 复杂伪类（`:not()`）在大型 DOM 上性能差
- 🟢 [nit] 未压缩的图片作为背景（大图未转 WebP/AVIF）
- 🟢 [nit] 字体文件未用 `font-display: swap` 或未做中文子集化（中文 webfont 体积爆炸）
- 🟢 [nit] `backdrop-filter` / `filter: blur()` 在移动端大量使用（GPU 压力）
- 🟢 [nit] 关键 CSS 未内联（首屏阻塞）；非关键 CSS 未异步加载
- 🟡 [important] 未用 `content-visibility: auto` 优化长列表渲染（现代浏览器）

## 8. 可访问性（a11y）

- 🔴 [must-fix] 仅用颜色传达信息（色盲用户无法区分）；加图标或文字辅助
- 🟡 [important] 文本对比度不足（WCAG AA 要求 4.5:1）；用工具检测
- 🟡 [important] 去除 `:focus` 轮廓（`outline: none`）且未提供替代焦点样式 → 键盘用户迷失
- 🟡 [important] 点击目标过小（< 24×24px，移动端建议 44×44px）
- 🟢 [nit] `font-size` 用 px 写死导致浏览器缩放/用户偏好失效（优先 rem）
- 🟡 [important] 用 `visibility`/`opacity` 隐藏内容但仍被读屏软件朗读（应 `aria-hidden` 配合）
- 🟢 [nit] 强制 `user-select: none` 阻止用户复制正文
- 🟢 [nit] 未用 `prefers-reduced-motion` 尊重用户减弱动画偏好（前庭障碍人群）

## 9. 安全覆盖与泄漏

- 🟡 [important] 样式全局污染：未加作用域的类名（如 `.title`、`.btn`）覆盖了第三方组件库样式
- 🟡 [important] 深度选择器（`::v-deep` / `:deep()` / `>>>`）滥用修改组件库内部样式（升级即失效）
- 🟡 [important] 第三方组件库样式被全局覆盖但无注释说明版本依赖
- 🟢 [nit] CSS Modules / scoped 样式中通过 `:global` 大量逃逸（作用域形同虚设）
- 🟡 [important] `position: fixed` 元素未考虑 transform 祖先（transform 会改变 fixed 的包含块）
- 🟢 [nit] z-index 魔法数字（应收敛为层级常量表）
- 🟢 [nit] 全局 reset 与组件库默认样式冲突（重复定义 box-sizing 等）

## 10. 现代特性与兼容

- 🟢 [nit] 未用 `:has()` 做父选择（旧浏览器需要 polyfill，评估目标环境）
- 🟢 [nit] 未用 `aspect-ratio` 固定宽高比（仍用 padding-top hack）
- 🟢 [nit] 未用 `inset` 简写（`top/right/bottom/left` 四行合一）
- 🟢 [nit] 逻辑属性未用（`margin-inline-start` 替代 `margin-left`，天然支持 RTL）
- 🟢 [nit] `gap` 未用于 flex（旧浏览器不支持时的降级缺失）
- 🟡 [important] 新特性未评估浏览器兼容（`subgrid`、`@container` 查询在旧版浏览器无效）；查询 [caniuse](https://caniuse.com) 并提供降级
- 🟢 [nit] 未用 `@layer` 管理层叠顺序（新项目推荐，明确优先级层级）
- 🟢 [nit] 厂商前缀残留（`-webkit-box-shadow` 等现代浏览器已无需）；用 autoprefixer 自动管理

## 11. CSS-in-JS / Tailwind / 原子化 CSS

### styled-components / Emotion

- 🟡 [important] 样式组件定义在渲染函数内（每次渲染生成新组件 → DOM 卸载重挂）；提到组件外
- 🟡 [important] 基于 props 的大量分支样式（`${p => p.isA ? ... : ...}` 嵌套过深）；拆变体或用 css 变量
- 🟡 [important] 动态样式值（props 中的随机值/时间戳）导致生成无限样式类（styled-components 运行时膨胀）
- 🟢 [nit] 运行时 CSS-in-JS 用于 SSR/性能敏感场景未评估零时方案（Linaria / vanilla-extract / Panda）
- 🟢 [nit] `css` prop 未配 babel 插件（开发体验与产物差异）

### Tailwind / 原子化 CSS

- 🟡 [important] `className` 超长（> 300 字符）未拆组件或用 `@apply` 提取
- 🟡 [important] 任意值语法滥用（`w-[347px]`、`text-[#3a7bd5]`）绕过设计令牌；应入 theme 配置
- 🟡 [important] `!important` 前缀（`!text-red-500`）滥用；应通过层叠顺序或变体解决
- 🟢 [nit] 响应式前缀顺序可读性差（`md:flex lg:block` 与设计意图不符）；统一 mobile-first 顺序
- 🟢 [nit] 未用 `safelist` 评估的动态类名（模板字符串拼接类名 purge 后丢失）；改完整类名映射
- 🟡 [important] 深色模式只用 `dark:` 类而未处理系统级切换（`class` vs `media` 策略选择）

### 通用（含 CSS Modules）

- 🟢 [nit] 样式与逻辑耦合过紧，无法被纯 CSS 复用（组件库场景需提供独立样式层）
- 🟡 [important] 运行时样式注入（CSS-in-JS 的 `<style>`）与 CSP `nonce`/`hash` 策略冲突未处理

## 12. 常见审查资源

- MDN CSS 文档（层叠、特异性、逻辑属性）
- WebAIM 对比度检测工具
- caniuse.com——特性兼容性查询
- CSS-Tricks Flexbox / Grid 完全指南
- WCAG 2.1 快速参考（a11y 审查基准）
