# CSS / Less / Sass 审查指南

先核对目标页面、组件库、构建工具、Stylelint 规则和支持的浏览器。沿变更定位到具体 DOM、命中的声明及用户操作。按 [SKILL.md](../SKILL.md) 定级，区分实际故障、项目规范与可选优化。

🔴 [must-fix] 阻塞合并 · 🟡 [important] 应当修复 · 🟢 [nit] 可选优化

## 按问题查找

| 现象 | 优先检查 |
| --- | --- |
| 样式没生效，别的页面却变了 | [层叠与作用域](#1-层叠与作用域) · [主题与变量](#4-主题与变量) |
| 长文本撑破布局、弹窗被遮住 | [布局与定位](#2-布局与定位) · [响应式与移动端](#3-响应式与移动端) |
| 编译后有差异、生产环境缺样式 | [Sass 与 Less](#5-sass-与-less) · [CSS Modules 与工具链](#6-css-modules-与工具链) |
| 键盘焦点丢失、滚动卡顿 | [可访问性](#7-可访问性) · [性能与兼容](#8-性能与兼容) |
| 准备提交意见 | [回归验证](#9-回归验证) · [官方资料](#官方资料) |

示例是独立片段。验证布局时在目标浏览器中查看实际几何尺寸和计算样式，DOM 模拟环境无法可靠测量换行、遮挡与滚动。

## 1. 层叠与作用域

### 选择器更具体，为什么仍然被覆盖

🟡 [important] 在开发者工具选中目标元素，强制触发相应的 hover、focus 或 disabled 状态。先查选择器匹配、媒体条件和样式加载，再按来源、重要性、层、特异性与顺序定位胜出声明。

```css
@layer library, app;

@layer library {
  .dialog .action { color: navy; }
}

@layer app {
  :where(.dialog) .action { color: green; }
}
```

**验证** · 在 `.dialog` 内放一个 `.action`。同一来源、普通声明下，后面的 app 层胜出，即便 library 内的选择器更具体。再加入未分层的普通规则 `.action { color: purple; }`，未分层规则胜出。对同一来源的 `!important` 声明，层的优先次序反转。

- `:where(...)` 自身的特异性为零。`:is()`、`:not()` 和 `:has()` 按参数列表中最高的特异性计算，混入 ID 可能抬高整条规则的权重。
- 行内普通样式可能压过样式表中的普通声明。动态值可传给 CSS 自定义属性，让断点、禁用态和主题继续由样式表管理。
- 检查 `!important` 的覆盖对象、来源和项目规则。只有在实际覆盖失控或违反明确规范时才按问题上报。避免机械增加选择器权重。

### 同一个按钮影响其他页面

```css
/* ❌ 在页面包里覆盖所有组件的同名按钮 */
.button { min-inline-size: 12rem; }

/* ✅ 限定在订单页的操作区 */
.order-actions > .button { min-inline-size: 12rem; }
```

检查懒加载页面访问前后的样式顺序、全局 reset、命名冲突和弹层挂载位置。优先使用组件库公开的主题变量或插槽。确需依赖内部类名时，记录适用版本和覆盖范围。

## 2. 布局与定位

### Flex 子项遇到超长文本

🟡 [important] 将一行内容替换为连续长字符串，再缩窄父容器。沿祖先链找到拒绝收缩的 flex 子项。省略号要加在实际承载文本的盒子上。

```css
.toolbar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.toolbar__title {
  flex: 1 1 0;
  min-inline-size: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toolbar__save { flex: none; }
```

**验证** · 将标题和保存按钮作为工具栏的直接子项。标题可截断但按钮必须留在容器内，完整标题应另有可访问的阅读方式。正文需要完整展示时优先考虑 `overflow-wrap: anywhere`。纵向布局中滚动区被撑开时查 `min-block-size: 0` 和可用高度。

### Grid 轨道与内容溢出

```css
.workspace {
  display: grid;
  grid-template-columns: 12rem minmax(0, 1fr);
  gap: 1rem;
}

.workspace__main { overflow-wrap: anywhere; }

@media (max-width: 40rem) {
  .workspace { grid-template-columns: minmax(0, 1fr); }
}
```

`1fr` 的自动最小值可能受最小内容宽度限制。`minmax(0, 1fr)` 允许轨道收缩，轨道内部的表格、图片和代码块仍需单独处理。宽表格可提供可达的局部滚动区。

| 症状 | 需要核实的条件 |
| --- | --- |
| 列宽分配不符 | `flex: auto` 使用内容或指定尺寸作基准。检查 `flex-basis`、剩余空间和最小尺寸。Grid 跨列超出显式轨道时检查隐式列。 |
| 绝对定位偏移 | 核对实际包含块。定位祖先、transform 等都可能参与，不能只看最近的 DOM 父级。 |
| fixed 弹窗随页面滚动 | 查祖先的 transform、filter、contain 等是否建立了新的包含块。 |
| z-index 再大也被遮住 | 沿祖先找层叠上下文和裁剪区域。子级无法靠增大 z-index 跨越祖先层叠上下文。检查顶层 dialog、Portal 或 Teleport 的挂载位置。 |
| sticky 不吸顶 | 找到最近的滚动机制祖先，检查 inset、滚动距离和父容器的可用高度。 |
| 浮动内容撑不起父级 | 检查是否需要 `display: flow-root` 建立新的块格式化上下文。 |

## 3. 响应式与移动端

### 工具栏遮住最后一项

```css
.page {
  min-block-size: 100vh;
  min-block-size: 100dvh;
  display: flex;
  flex-direction: column;
}

.page__main { flex: 1 0 auto; }
.page__footer { padding-block-end: calc(1rem + env(safe-area-inset-bottom, 0px)); }
```

这是页脚随内容移动的方案。若要求底栏始终固定，确保内容区预留实际底栏高度，聚焦最后一个输入框时还能看见输入与错误提示。

- 核对 viewport 设置、地址栏展开与收起、软键盘、横竖屏和安全区。`dvh` 不能保证所有系统键盘行为一致。
- 在设计断点前后各检查一个宽度，并测试组件放入窄侧栏的情况。断点用 px 本身合法，关注实际布局是否断裂。
- 需要适配不同书写方向时检查 `margin-inline-start`、`padding-inline` 和 DOM 阅读顺序。纯视觉反转可能让键盘顺序与界面相反。

### 按组件可用宽度切换

```css
.card-host { container-type: inline-size; }
.card { display: grid; gap: 1rem; }

@container (min-width: 32rem) {
  .card { grid-template-columns: 8rem minmax(0, 1fr); }
}
```

查询容器应为目标元素的祖先。固定视口，只调整 `.card-host` 的宽度。旧浏览器忽略查询时仍有单列布局，核对图片和标题是否可读。

## 4. 主题与变量

### 自定义属性有回退值，为什么颜色仍然不对

```css
:root { --action-color: #174ea6; }
[data-theme="dark"] { --action-color: #b4d0ff; }
.action { color: var(--action-color, #174ea6); }
```

- 🟡 [important] 变量缺失时可采用 `var()` 的回退值。若变量已定义为 `16px`，替换后 `color: 16px` 无效，通常会继承文本颜色。回退值不会替你校验类型。
- 弹窗挂在主题容器之外时，检查自定义属性的继承链。切换浅色、深色和跟随系统三种实际支持的模式，覆盖禁用、悬停与焦点。
- 🟢 [nit] 依据颜色或间距的语义复用设计令牌。编译阶段常量和运行时主题变量可以共存。需要限定类型、控制继承或插值时再评估 `@property`。

## 5. Sass 与 Less

### 先确认是哪一种导入

| 语法 | 如何判断 |
| --- | --- |
| Dart Sass `@import` | 自 1.80.0 起弃用。迁移前查 Sass 实现、构建插件和全局注入。`@use` 提供当前模块的命名空间，`@forward` 对外转发成员。 |
| Less `@import` | 仍是 Less 的导入机制。`(reference)` 适合引用定义而不直接输出全部样式。替换前确认是否需要被导入文件中的基础样式。 |
| 原生 CSS `@import` | 检查最终是否保留运行时请求、加载先后和层顺序。构建产物可能已经内联。 |

```scss
@use "sass:math";
@use "sass:color";

$gap: 16px;
$brand: #215ea6;

.panel {
  padding: math.div($gap, 2);
  border-color: color.adjust($brand, $lightness: -8%);
  &__title { margin: 0; }
}
```

```less
@gap: 16px;

.panel {
  padding: (@gap / 2);
  &__title { margin: 0; }
}
```

**验证** · 使用项目真实配置编译。预期两者都输出 `padding: 8px` 和独立的 `.panel__title`。Sass 数学除法与 CSS 的斜杠分隔符语义不同。Less 运算受版本和 math 配置控制。

- 嵌套、循环和 `@extend` 以生成的选择器和产物体积为准。核对是否意外组合无关选择器、重复输出整套样式或改变断点顺序。
- 🟢 [nit] 带参数的复用适合 mixin，Sass 中共享规则可考虑占位符。改色函数时对照真实色值及对比度。验证 `@use` 引入的模块是否依赖隐式全局变量。

## 6. CSS Modules 与工具链

- 🟡 [important] **作用域穿透** · 检查 CSS Modules 的 `:global`、Vue 的 `:deep()`、全局 reset 和第三方样式覆盖。比较相邻组件及弹层，确认私有样式没有扩散。
- 🟡 [important] **CSS-in-JS** · 在渲染函数中创建 styled 组件可能导致重挂。高频动态值可能持续生成新规则，检查样式节点数量与 SSR 注入顺序。核对 CSP、nonce 和框架要求的编译插件。
- 🟡 [important] **Tailwind 与原子化 CSS** · 按实际版本和扫描源确认生产构建能发现完整类名。注意工作区共享包、模板文件、动态状态、暗色和响应式变体。

```ts
// ❌ 仅拼接 'text-' + tone + '-700'，扫描器可能找不到完整类名
const statusClass = {
  success: 'text-green-700',
  error: 'text-red-700',
} as const

export function classFor(status: keyof typeof statusClass) {
  return statusClass[status]
}
```

**验证** · 在生产产物中查找两个选择器，逐个切换状态并查看最终颜色。若类名由后端提供，先收窄到支持的集合。确需补充扫描时区分 Tailwind v3 的 safelist 与 v4 对应版本的 source 配置。

## 7. 可访问性

### 看不见的控件还能按到吗

| 方式 | 布局、交互与辅助技术 |
| --- | --- |
| `opacity: 0` | 保留布局，通常仍可点击、聚焦并出现在无障碍树中。 |
| `pointer-events: none` | 影响指针命中，键盘仍可能聚焦。 |
| `visibility: hidden` | 保留布局，元素通常无法聚焦并从无障碍树移除。检查后代是否显式改回 visible。 |
| `display: none` 或普通 `hidden` | 默认不参与布局且不可交互。检查作者样式是否覆盖 hidden 的默认显示规则。 |
| `inert` | 子树不可交互、不能正常聚焦并从无障碍树移除，仍可见。适合暂时禁用的区域。 |
| `aria-hidden="true"` | 影响辅助技术暴露，不负责视觉隐藏或阻止聚焦。避免用于可聚焦元素及其祖先。 |

**验证** · 关闭抽屉后用 Tab 和 Shift+Tab 遍历。焦点不应进入隐藏区域。关闭前若焦点位于抽屉内，应让焦点回到合理位置。弹窗打开时还要检查背景控件是否可操作。

### 焦点、颜色和尺寸

```css
.action:focus-visible {
  outline: 3px solid currentColor;
  outline-offset: 3px;
}

@media (forced-colors: active) {
  .action:focus-visible { outline-color: Highlight; }
}

@media (prefers-reduced-motion: reduce) {
  .drawer { transition: none; animation: none; }
}
```

按产品适用的标准检查。采用 WCAG 2.2 AA 时，注意以下边界。

- 🔴 [must-fix] 关键操作无法用键盘完成，或错误只用颜色表达且没有其他可辨别提示。补充可见文字、关联说明与键盘路径。
- 🟡 [important] 普通文本对比度至少 4.5∶1，大文本至少 3∶1。大文本通常为不小于 18pt 或加粗 14pt。对识别控件或状态所必需的非文本视觉信息，核实适用的 3∶1 要求及例外。
- 🟡 [important] 目标尺寸按 24×24 CSS 像素或标准允许的间距等例外判定。测量实际可点击区域，图标本身的尺寸不足以定级。
- 检查焦点是否清晰、是否被 sticky 元素遮挡。文字放大 200% 时不应丢失内容或功能。一般纵向内容检查 320 CSS 像素宽度下的重排，二维表格等必要布局另评估。
- 减弱动画后仍需正确完成关闭与清理。检查实现是否只依赖 `transitionend`。px 字号本身不会禁用浏览器页面缩放。

## 8. 性能与兼容

| 现象 | 需要的证据与处理 |
| --- | --- |
| 滚动、弹层动画卡顿 | 录制布局、绘制与合成耗时。适合时试用 transform 或 opacity，再验证效果。它们不保证在独立合成层执行。 |
| 内存随操作增加 | 检查长期 `will-change`、大面积模糊、高频动态规则和离屏图层。仅在测量有收益时保留。 |
| 首屏文字或图片跳动 | 核对实际字体加载、字形覆盖、回退字体指标及图片宽高比。`font-display: swap` 仍可能发生布局偏移。 |
| 长页面首次渲染慢 | 评估 `content-visibility: auto` 和占位尺寸，验证页内查找、滚动恢复与读屏行为。它不会减少已创建的 DOM 节点。 |
| 特定浏览器整块不可用 | 对照项目 Browserslist、运行容器与构建产物。为关键功能保留基础样式，再用 `@supports` 增强。 |

```css
/* 默认保留文字反馈，支持 :has 时再强调包含错误的分组 */
.field-error { font-weight: 600; }

@supports selector(:has(*)) {
  .field:has([aria-invalid="true"]) { border-inline-start: 3px solid currentColor; }
}
```

## 9. 回归验证

结合本次变更选择场景，记录浏览器版本、视口、触发状态、命中的规则和指标。Stylelint 输出按项目规则定级，视觉与交互仍需单独验证。

- [ ] 检查断点前后、长文本、窄容器、空内容和异常尺寸。
- [ ] 查看普通、悬停、禁用、焦点、错误和已选状态的最终样式。
- [ ] 键盘顺序、弹层焦点、文本可读性和放大后的功能符合预期。
- [ ] 切换主题、路由、方向或挂载位置后，相邻组件样式不受影响。
- [ ] Sass、Less、原子类和 CSS-in-JS 已核对相关的生产产物与注入顺序。
- [ ] 性能结论有测量或具体机制依据，未测的设备与交互已说明。

**意见示例** · 🟡 [important] `Toolbar.module.css:18` 的标题保留了最小内容宽度。容器缩到 320px 并输入连续订单号后，保存按钮被挤出可视范围。建议让标题所在的 flex 子项可收缩，并回归长标题与键盘操作。

## 官方资料

[CSS 层叠](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_cascade/Cascade) · [Flex 尺寸](https://developer.mozilla.org/en-US/docs/Web/CSS/flex) · [Sass 导入迁移](https://sass-lang.com/documentation/breaking-changes/import/) · [Less 导入](https://lesscss.org/features/#import-atrules-feature) · [Tailwind 类扫描](https://tailwindcss.com/docs/detecting-classes-in-source-files) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/) · [目标尺寸例外](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
