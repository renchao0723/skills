# 通用前端审查清单

按 [SKILL.md](../SKILL.md) 的范围和流程核对本次变更。先明确哪个用户、做了什么操作、期望得到什么结果。沿输入、状态更新、渲染和外部调用检查实际行为。一个原因引发多个症状时，合并为一条有证据的发现。

| 级别 | 适用条件 |
| --- | --- |
| 🔴 [must-fix] 阻塞合并 | 已确认的强制规则违反、严重功能错误、安全或合规问题。遇到主指南规定的停止条件，立即报告并等待决定。 |
| 🟡 [important] 应当修复 | 有实际触发场景的功能、兼容性或性能问题，或项目规则明确要求的警告。 |
| 🟢 [nit] 可选优化 | 有具体可读性或维护收益的改进。纯粹偏好可省略。 |

## 按问题查找

| 变更范围 | 重点与入口 |
| --- | --- |
| Angular、Svelte、原生脚本 | [Angular](#1-angular-17) · [Svelte](#2-svelte-5) · [JavaScript](#3-javascript-数据与交互) |
| React、Vue | [React 组件身份与 Hooks](react-review.md) · [Vue 响应性与生命周期](vue-review.md) |
| TypeScript、样式 | [数据边界与类型测试](typescript-review.md) · [布局、主题与可访问性](css-review.md) |
| 外部数据与第三方服务 | [数据保护](#4-安全与数据保护) · [授权与隐私](#5-授权与隐私) |
| 首屏、交互、失败与恢复 | [性能](#6-性能与资源) · [国际化与错误处理](#7-国际化与错误处理) · [提交前复核](#8-提交前复核) |

示例按独立片段阅读。优先复用项目已有的类型、工具、框架机制和测试设施。对不适用的检查项直接跳过。

## 1. Angular 17+

### 输入变了，列表为什么没更新

🟡 [important] 从父组件传值追到子组件实际读取时机。构造函数中输入通常尚未设置。依赖首个输入的初始化可放在 `ngOnInit`，需要响应后续变化时再看 `ngOnChanges`、输入信号或模板绑定。

```ts
import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core'

@Component({
  selector: 'app-orders',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <button type="button" (click)="add()">新增</button>
    <p>共 {{ count() }} 条</p>
    @for (order of orders(); track order.id) {
      <span>{{ order.id }}</span>
    }
  `,
})
export class OrdersComponent {
  readonly orders = signal<{ id: number }[]>([])
  readonly count = computed(() => this.orders().length)
  private nextId = 1

  add() {
    const item = { id: this.nextId++ }
    // ❌ this.orders().push(item) 无法通知依赖该信号的 computed
    this.orders.update(rows => [...rows, item])
  }
}
```

**验证** · 连续新增两条，确认列表行数与计数都为 2。手动触发的变更检测可能让模板读到变更后的数组，但依赖未失效的 computed 仍可能保留旧值。

- **OnPush** · 输入引用变化、组件事件、模板读取的信号变化或显式标记都可能触发检查。先核实项目版本、实际策略和数据更新路径。
- **迭代与模板** · 可排序记录使用稳定业务键，静态集合可按位置跟踪。模板方法如果重复执行重计算，先量化成本，再考虑纯管道或 computed。
- **副作用** · 用 computed 表达派生值。检查 effect 是否反复写回被追踪的依赖。按项目版本核对信号写入限制。
- **工程约定** · standalone 与 NgModule、`inject()` 与构造函数注入可按现有架构选用。DOM 操作要考虑渲染平台、元素可用时机与卸载清理。

### 订阅属于谁

🟡 [important] 优先查数据源能否自行完成，以及模板是否已经通过 AsyncPipe 管理订阅。长期事件流若由组件持有，要随组件销毁释放。以下片段在 Angular 注入上下文中创建实例。

```ts
import { DestroyRef, Directive, inject } from '@angular/core'
import { takeUntilDestroyed } from '@angular/core/rxjs-interop'
import { interval } from 'rxjs'

@Directive({ selector: '[appTicker]', standalone: true })
export class TickerDirective {
  private readonly destroyRef = inject(DestroyRef)
  ticks = 0

  ngOnInit() {
    interval(1000)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => { this.ticks++ })
  }
}
```

在生命周期方法中调用时显式传入 `DestroyRef`。若使用根服务的销毁上下文，订阅可能跟应用同寿命。反复进入、离开页面，用模拟计时器检查旧实例是否仍在更新。

## 2. Svelte 5

### 直接解构 props 与保存初值

`$props()` 的顶层解构是 runes 模式的常规写法。区别在于后续读取是否发生在响应式上下文中。

```svelte
<script lang="ts">
  let { price, quantity = 1 }: { price: number, quantity?: number } = $props()
  let subtotal = $derived(price * quantity)
</script>

<output>{subtotal}</output>
```

**验证** · 父级从 `price=10` 切换到 `price=20`，数量设为 3，输出应为 60。若只在初始化时执行 `const subtotal = price * quantity`，初始值可能保留。需要独立编辑草稿时另查保存和重置契约。

### 响应式依赖与清理

```svelte
<script lang="ts">
  let { enabled, tick }: { enabled: boolean, tick: () => void } = $props()

  $effect(() => {
    if (!enabled) return
    const timer = setInterval(tick, 1000)
    return () => clearInterval(timer)
  })
</script>
```

- 🟡 [important] `$effect` 在浏览器运行，跟踪同步读取的依赖。检查依赖变化和销毁前是否释放旧资源。反复切换 enabled 后只应保留一份计时器。
- 🟡 [important] `$state` 的深层代理可跟踪普通对象和数组的内部变化。再次解构嵌套基本值时可能只保留快照。父级拥有的数据由回调或约定的 `$bindable` 双向绑定更新。
- 🟢 [nit] 按组件的编译模式检查 runes、旧版 `$:` 和事件语法。不同组件可以处于不同迁移阶段。列表重排时检查 `{#each rows as row (row.id)}` 的身份稳定性。

## 3. JavaScript 数据与交互

### 空值、输入和排序

```js
// ❌ parseInt('12px', 10) 会得到 12，不能证明整个输入合法
function parseQuantity(text) {
  const value = text.trim()
  if (!/^[0-9]+$/.test(value)) throw new TypeError('请输入非负整数')
  const quantity = Number(value)
  if (!Number.isSafeInteger(quantity)) throw new RangeError('数量超出范围')
  return quantity
}

function sortedPrices(values) {
  return [...values].sort((a, b) => a - b)
}
```

**验证** · 本例允许前导零。`'08'` 得到 8，`'0'` 保留为 0，空白、带单位的字符串和超出安全整数范围的值应被拒绝。排序输入 `[10, 2, 1]`，结果为 `[1, 2, 10]`，原数组保持不变。

| 审查点 | 应验证的边界 |
| --- | --- |
| 默认值与比较 | `||` 会覆盖 0、空字符串和 false。仅缺省时回退用 `??`。宽松比较结合明确的类型转换意图及项目规则判断。 |
| 金额与精度 | 明确币种小数位、舍入时点和安全范围。按最小货币单位或十进制方案计算，验证退款、折扣与多项合计。 |
| 日期与时间 | 明确自然日与时间点，约定输入格式、时区与跨日规则。测试月末、闰日、夏令时边界。 |
| 提交与并发 | 同时绑定点击和表单提交时验证单次操作的请求数。区分要求顺序、允许部分成功与全部成功的任务，参照[异步任务](typescript-review.md#6-异步任务与竞态)。 |
| 资源寿命 | 核对事件、定时器、观察器、对象 URL 和订阅的持有者。弹层反复打开、节点替换或页面退出后检查是否仍有过期回调。 |

### 事件绑定在旧节点上

```js
function bindSave(button, save) {
  function onClick() { save() }
  button.addEventListener('click', onClick)
  return () => button.removeEventListener('click', onClick)
}
```

示例假设 `save` 自行处理失败。移除监听时复用注册时的目标、函数和捕获模式。替换按钮时先清理旧节点再绑定新节点，验证旧按钮不再触发、新按钮只触发一次。

## 4. 安全与数据保护

结合 [SKILL.md](../SKILL.md) 的停止条件处理已确认的密钥泄漏、许可证冲突与未告知的个人信息采集。报告只保留必要的脱敏证据。对依赖网关、服务端或发布配置才能确认的事实，明确证据范围。

| 场景 | 防护与验证依据 |
| --- | --- |
| 文本与富文本 | 默认使用文本插值或 `textContent`。确需 HTML 时核对项目统一净化策略。覆盖 `v-html`、`dangerouslySetInnerHTML`、`innerHTML` 和 Angular 信任绕过 API 的数据约定。 |
| 动态执行 | 业务数据按数据格式解析，禁止将不可信内容交给 `eval`、`new Function` 或字符串形式的定时器执行。 |
| 身份与写操作 | 权限由服务端执行。对自动携带 Cookie 的状态变更请求，核对框架 CSRF 机制、来源检查和 Cookie 策略。SameSite 通常是纵深防护的一环。 |
| 凭据与存储 | 客户端构建产物可被读取。区分公开标识与服务端秘密。核对浏览器存储、缓存、错误上报、URL 和日志中的敏感字段。HttpOnly 限制脚本读取 Cookie，其他保护仍需独立确认。 |
| 跳转与消息 | 外部导航按解析后的协议和目标站点判断。编码单个查询参数不能代替目的地校验。跨窗口通信限定目标来源，接收时确认 origin、预期窗口和消息结构。 |
| 输入与文件 | 明确可接受的字段、长度和结构。对象合并只选择允许字段。限制高成本正则的输入规模。文件名、路径与权限由服务端按业务范围复核。 |
| 依赖与外部资源 | 对照锁定版本、现有公告和实际发布产物区分构建与运行依赖。固定版本的第三方脚本按部署能力核对 SRI、跨域设置与 CSP。 |

## 5. 授权与隐私

### 许可证与素材

🔴 [must-fix] 已确认与交付方式冲突的许可证义务或明确无权使用的素材，按主指南上报。材料缺失时列出待补证据，避免仅凭许可证名称推断商业使用结论。

| 对象 | 需要核对的证据 |
| --- | --- |
| npm 包、复制代码与打包工具 | 实际版本的许可证、双重许可选项、修改记录、最终产物包含内容、分发或网络服务方式。按适用条款确认署名、NOTICE、源码提供等义务。 |
| 字体、图片、图标与音视频 | 来源与授权范围，是否允许商用、嵌入、修改及再分发。引用系统已安装字体和随应用分发字体文件分别判断。 |
| SDK、第三方接口与内容 | 服务条款、调用授权、数据用途、地区要求及启用范围。医疗、金融等场景按目标市场和实际业务核对披露要求。 |

**示例** · 开发依赖出现在锁文件中，只能证明项目解析到该依赖。再看构建产物、代码生成方式和许可文件，明确交付给用户的部分。对解释不确定的条款交由相应负责人确认。

### 埋点、日志与第三方 SDK

- 记录采集字段、目的、接收方、保留期限与触发时间。核对适用地区、处理依据、告知及需要同意时的授权流程。
- 用测试数据覆盖首次访问、拒绝、同意与撤回。确认 SDK 初始化、自动上报、失败重试与离线队列符合各阶段允许的范围。
- 事件只提交必要字段，避免直接展开用户对象。检查日志和错误上下文的二次采集。散列标识仍可能关联到个人。

```js
// 假设用于统计流程完成情况，仅需要步骤和结果
function checkoutEvent(step, succeeded) {
  return { event: 'checkout_step', step, succeeded }
}
```

检查调用方传入的 step 是约定的步骤代号。验证最终请求体及 SDK 自动添加的字段，单看构造函数不足以判断实际出站数据。

## 6. 性能与资源

先固定设备、数据量、网络与缓存条件，再比较改动前后同一条操作路径。优先使用项目已有性能预算及测试报告。

| 症状 | 查看什么 | 可验证的改进 |
| --- | --- | --- |
| 首屏主图显示晚 | LCP 元素、请求发起时间、资源尺寸、渲染阻塞 | 避免延迟加载首屏关键图。为首屏外图片评估懒加载，按实际展示尺寸提供资源。 |
| 输入或点击延迟 | INP、长任务、同步解析、渲染次数 | 拆分计算、减少无关更新或将适合的工作移到 Worker。复测相同交互。 |
| 页面跳动 | CLS、图片占位、字体替换和异步插入 | 提前预留宽高比，核对字体指标与加载时机。 |
| 包体或请求变大 | 构建分析、重复依赖、语言包、请求瀑布图、JSON 解析成本 | 验证按需加载、分页、缓存或压缩是否减少关键路径开销。 |
| 长列表滚动慢 | 实际 DOM、布局绘制时间、单行成本 | 评估分页或虚拟滚动，复测滚动末尾、键盘焦点与行内状态。 |

🟢 [nit] 清理调试输出时遵循项目规则。含个人信息或凭据的日志按数据保护规则处理。将实验室结果和真实用户数据分开说明，避免用单次截图推断普遍表现。

## 7. 国际化与错误处理

### 币种与显示语言分开传递

```js
function displayPrice(amount, locale, currency) {
  return new Intl.NumberFormat(locale, { style: 'currency', currency }).format(amount)
}
```

示例输入按主货币单位计。切换语言后核对分隔符、负数、零值和币种小数位，避免把显示语言直接当作结算币种。日期格式化时明确时区，数量文案检查复数规则。翻译缺失、长文案和从右到左排版可结合[样式指南](css-review.md)复核。

### 请求的每种结果都能落地吗

| 状态 | 用户应能观察到的结果 |
| --- | --- |
| 首次请求与刷新 | 加载反馈明确，旧数据保留或清空符合业务要求。 |
| 成功但无数据 | 明确空态，允许调整筛选条件。 |
| 网络、HTTP 或数据格式错误 | 说明下一步怎么做，按需保留草稿与提供重试。技术详情走脱敏后的诊断渠道。 |
| 取消、导航与过期请求 | 旧响应无法覆盖当前结果。正常取消不会变成失败提示。 |
| 局部组件异常 | 页面其余部分按预期可用。核对框架边界、全局错误与未处理拒绝的上报是否遗漏或重复。 |

检查用户能否通过键盘完成主要流程，表单标签、错误、加载和成功反馈能否被辅助技术感知。对焦点与对比度查阅[可访问性](css-review.md#7-可访问性)。

## 8. 提交前复核

- [ ] 已确认审查范围、版本与项目规范，区分本次新增问题和遗留行为。
- [ ] 正常、空值、边界输入与失败恢复均有明确预期。
- [ ] 快速切换、并发、取消和卸载后，状态与资源数量正确。
- [ ] 数据流、授权及隐私结论有可定位的证据，敏感信息已脱敏。
- [ ] 性能意见关联具体交互和测量方法。
- [ ] 键盘、翻译、时区和金额按适用场景验证。
- [ ] 每条意见包含位置、证据、触发条件、影响和修复建议，标明实际执行的检查与验证缺口。

**意见示例** · 🟡 [important] `cart.js:38` 用 `quantity || 1` 恢复数量。用户选择 0 后重新打开购物车会看到 1。若 0 表示暂不购买，建议改用 `quantity ?? 1`，并覆盖 0、1 与字段缺失三种输入。

## 官方资料

[Angular Signals](https://angular.dev/guide/signals) · [Angular 订阅清理](https://angular.dev/api/core/rxjs-interop/takeUntilDestroyed) · [Svelte props](https://svelte.dev/docs/svelte/$props) · [Svelte effect](https://svelte.dev/docs/svelte/$effect) · [Intl](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl) · [Web Vitals](https://web.dev/articles/vitals) · [SPDX](https://spdx.org/licenses/)
