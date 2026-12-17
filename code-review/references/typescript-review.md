# TypeScript 审查指南

先确认目标包的 TypeScript 版本、实际生效的 tsconfig、ESLint 配置和运行环境。沿本次改动追到调用方，按 [SKILL.md](../SKILL.md) 给出位置、证据、原因和修复建议。缺少关键上下文时标明待确认的条件。

| 级别 | 如何定级 | 示例 |
| --- | --- | --- |
| 🔴 [must-fix] 阻塞合并 | 违反项目强制规则或已证实会造成严重后果 | 新增编译错误、保存时覆盖其他记录 |
| 🟡 [important] 应当修复 | 有可复现的错误路径或明确的维护风险 | 空列表崩溃、过期请求覆盖当前结果 |
| 🟢 [nit] 可选优化 | 行为正确，有具体的可读性或维护收益 | 简化重复类型、标明只读意图 |

## 按问题查找

| 改动或现象 | 先查哪里 |
| --- | --- |
| 编译能过，接口数据却让页面崩溃 | [1. API 边界与类型收窄](#1-api-边界与类型收窄) · [2. 严格模式与空值](#2-严格模式与空值) |
| 公共函数改动后调用方推断变差 | [3. 泛型与公共契约](#3-泛型与公共契约) · [4. 高级类型与状态设计](#4-高级类型与状态设计) |
| 编辑后原数据变了，或搜索结果倒退 | [5. 只读与共享引用](#5-只读与共享引用) · [6. 异步任务与竞态](#6-异步任务与竞态) |
| 本地能跑，构建或消费包时报错 | [7. 模块解析与构建](#7-模块解析与构建) · [8. 类与版本差异](#8-类与版本差异) |
| 判断规则是否适用、如何证明已修复 | [9. ESLint 与项目配置](#9-eslint-与项目配置) · [10. 类型测试与运行时测试](#10-类型测试与运行时测试) |
| 输出评审意见 | [11. 提交前复核](#11-提交前复核) · [官方资料](#官方资料) |

示例按独立模块阅读，涉及跨文件导入时使用对应的示例或项目模块。❌ 标出当前场景的风险，✅ 展示对应的修正。带 `@ts-expect-error` 的行是预期被编译器拒绝的反例，放在类型测试中使用。

## 1. API 边界与类型收窄

### 接口返回值真的符合声明吗

🟡 [important] 从 `response.json()`、`JSON.parse`、缓存和第三方回调进入的数据，要追到实际校验位置。返回类型、泛型参数和 `as` 断言都不会校验运行时内容。若客户端已统一解码，核实它覆盖了本次使用的字段。

```ts
interface User {
  id: string
  name: string
}

// ❌ 只确认字段存在，{ id: "u1", name: 42 } 也能通过
function unsafeUser(value: unknown): value is User {
  return typeof value === 'object' && value !== null
    && 'id' in value && 'name' in value
}

// ✅ 检查实际会使用的字段，返回经过校验的对象
export function parseUser(value: unknown): User {
  if (typeof value !== 'object' || value === null
    || !('id' in value) || typeof value.id !== 'string'
    || !('name' in value) || typeof value.name !== 'string') {
    throw new TypeError('Invalid user')
  }
  return { id: value.id, name: value.name }
}

export async function loadUser(id: string, signal: AbortSignal): Promise<User> {
  const response = await fetch('/api/users/' + encodeURIComponent(id), { signal })
  if (!response.ok) throw new Error('HTTP ' + response.status)
  const body: unknown = await response.json()
  return parseUser(body)
}
```

**验证** · 分别传入合法用户、`null`、缺少姓名、姓名为数字的对象。后三种输入应在边界被拒绝，避免到渲染时才在 `name.trim()` 报错。对列表还要验证数组本身和每个元素。

- **any 与 unknown** · 追踪不受检查的值是否进入公共返回值、持久化或渲染。即使只有一处 `any` 也可能绕过校验。泛型 `get<T>()` 若只做 `as T`，调用方可声明任意类型。
- **类型守卫** · 编译器信任 `value is User`。检查关键字段、可选项和反例。若两种类型都有 `length`，如 `string` 与 `string[]`，直接读取即可。仅数组操作才需要进一步收窄。
- **DTO 与提交数据** · 核对字段命名、空值约定和接口版本。对象结构兼容允许多余属性流入，`Pick`、`Omit` 和 `satisfies` 不会删除实际字段。

```ts
type ProfileUpdate = { name: string }
const account = { name: 'Ada', role: 'admin' }

const wide: ProfileUpdate = account                 // ❌ 序列化时仍有 role
const body: ProfileUpdate = { name: account.name } // ✅ 只提交允许的字段
```

### DOM 查询

🟡 [important] 节点可能尚未挂载、已经移除，或实际元素类型与预期不同。`getElementById` 没有泛型参数。`querySelector<HTMLInputElement>` 提供静态类型提示，动态页面仍需核实节点。

```ts
function readEmail(): string | undefined {
  const element = document.getElementById('email')
  if (!(element instanceof HTMLInputElement)) return undefined
  return element.value.trim()
}
```

## 2. 严格模式与空值

### 先看实际生效的配置

沿 `extends`、项目引用和包脚本找到目标文件所属的配置。可用项目里的 `tsc --showConfig -p tsconfig.json` 展开选项。用已有类型检查脚本验证，避免只给 `tsc` 传单文件而漏掉项目配置。

| 选项 | 要验证的行为 |
| --- | --- |
| `strict` | 开启一组严格检查，子项仍可单独覆盖。区分本次关闭的保护、项目原有设置和编译器升级产生的差异。 |
| `strictNullChecks` | 找不到记录、取消选择、可选参数缺失时是否仍会解引用。 |
| `noImplicitAny` | 发现无法推断的隐式 any。显式 any 和来自依赖的 any 另查其传播。 |
| `useUnknownInCatchVariables` | 捕获值可能是字符串或其他值。读取 `message` 前用 `instanceof Error` 等方式收窄。 |
| `noUncheckedIndexedAccess` | 为可能缺失的数组元素或索引签名读取加入 `undefined`，需单独开启。 |
| `exactOptionalPropertyTypes` | 区分属性缺失与显式写入 `undefined`，需单独开启并启用 `strictNullChecks`。 |

🔴 [must-fix] 如果本次修改绕过强制检查或使目标包无法编译，给出具体配置差异和诊断。已有项目未开启某个可选项时，先找本次改动造成的行为变化。

### 空数组和空字符串

```ts
function firstPrice(prices: readonly number[]): string {
  // ❌ prices[0]!.toFixed(2) 在空数组上会抛错
  const first = prices.at(0)
  return first === undefined ? '暂无价格' : first.toFixed(2)
}
```

`at(0)` 也可能返回 `undefined`，并要求运行时支持 ES2022 对应 API。旧环境可用 `prices[0]` 加同样的判断。用 `[]` 和 `[0]` 分别验证空态和零元价格。只有 `null` 或 `undefined` 需要默认值时用 `??`，保留 `0`、`false` 和空字符串。

### 更新接口中的缺省与清空

假设服务端约定字段缺失表示保留原值，`null` 表示清空，字符串表示覆盖。

```ts
type Patch = { nickname?: string | null }

function makePatch(nickname: string | null | undefined): Patch {
  return nickname === undefined ? {} : { nickname }
}
```

**验证** · 检查实际请求体、对象展开后的结果和 `'nickname' in patch`。即使 JSON 序列化省略值为 `undefined` 的属性，合并对象时该属性也可能覆盖原值。

## 3. 泛型与公共契约

### 返回类型应跟随哪个参数

🟡 [important] 审查泛型时，用两个不同调用点验证输入与输出的关系。看约束能否阻止错误调用，也看调用方是否被迫断言才能传入合法值。

```ts
const person = { name: 'Ada', age: 32 }

// ❌ key 与返回类型脱节，读取 age 仍得到 string | number
function readWide<T>(obj: T, key: keyof T): T[keyof T] {
  return obj[key]
}

// ✅ K 记录本次传入的键，T[K] 保留对应的值类型
export function read<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key]
}

const age: number = read(person, 'age')
// @ts-expect-error 访问未声明的字段应失败
read(person, 'email')
```

- `keyof typeof person` 只有 `'name'` 和 `'age'`。键还可能包含数字或 symbol。只有需要字符串键的操作才使用 `Extract<keyof T, string>`。
- `Object.keys` 只返回可枚举的自有字符串键，运行时对象还可能有额外字段。将结果断言为 `(keyof T)[]` 前检查数据来源。
- 🟢 [nit] 泛型只连接一个位置且推断没有收益时可简化。默认类型适合有自然缺省值的 API。检验默认值缺席时是否能安全处理 `unknown`。
- **公共签名** · 比较导出函数的推断结果、生成的声明文件与消费方。可用显式返回类型固定契约。`Parameters` 和 `ReturnType` 对有多条重载签名的函数取最后一条，按真实调用另测关键重载。

### 结构相同，业务含义不同

当用户 ID 与订单 ID 都是字符串且传错会访问错误记录时，优先利用已有的前缀或经校验的品牌类型。品牌标记只在类型系统内生效。

```ts
type UserId = `user_${string}`
type OrderId = `order_${string}`

function orderPath(id: OrderId) {
  return '/orders/' + encodeURIComponent(id)
}

const buyer: UserId = 'user_7'
// @ts-expect-error 用户 ID 不能用于订单路径
orderPath(buyer)
```

## 4. 高级类型与状态设计

### 新增状态后所有分支都处理了吗

🟡 [important] 多个可选字段容易允许矛盾状态。若业务要求成功和失败互斥，可用判别联合，并在渲染或 reducer 中检查穷尽性。

```ts
type Load<T> =
  | { kind: 'loading' }
  | { kind: 'ready', data: T }
  | { kind: 'error', message: string }

function assertNever(value: never): never {
  throw new Error('Unexpected state')
}

function label(state: Load<string>): string {
  switch (state.kind) {
    case 'loading': return '加载中'
    case 'ready': return state.data
    case 'error': return state.message
    default: return assertNever(state)
  }
}
```

**验证** · 在类型测试中加入 `{ kind: 'empty' }`，确认缺少分支会令 `assertNever(state)` 报错。外部输入仍需先解析，避免把未知值断言成合法状态。

### 条件类型是逐项判断还是整体判断

```ts
type Each<T> = T extends string ? 'yes' : 'no'
type Whole<T> = [T] extends [string] ? 'yes' : 'no'

type Mixed = Each<string | number>    // 'yes' | 'no'
type All = Whole<string | number>     // 'no'
type Empty = Each<never>              // never
type Item<T> = T extends readonly (infer U)[] ? U : never
type RowId = Item<readonly number[]>  // number
```

只有检查位置是裸类型参数时才自动分配。还原异步函数结果可用 `Awaited<ReturnType<typeof fn>>`。嵌套条件难以解释时，按中间结果命名，并添加联合、只读元组和 `never` 的用例。

### 映射键与事件载荷

```ts
type Listeners<T> = {
  [K in keyof T as `on${Capitalize<string & K>}`]?: (value: T[K]) => void
}

const events: Listeners<{ saved: number, closed: boolean }> = {
  onSaved: id => console.log(id.toFixed()),
  onClosed: confirmed => console.log(confirmed),
}
```

检查重命名后是否丢失数字或 symbol 键、不同键是否映射到同一名称。`-?` 去掉可选修饰，`-readonly` 去掉只读修饰。常见转换优先看 `Partial`、`Required`、`Readonly`、`Pick`、`Omit`、`Record` 能否表达。大型模板字面量联合可能产生笛卡尔积，性能结论用编译诊断佐证。

## 5. 只读与共享引用

### 为什么拷贝数组后原记录还是变了

🟡 [important] 当调用方需要保留原顺序或支持撤销时，检查 `sort`、`reverse`、`splice` 和对嵌套对象的写入。数组复制只隔离容器。

```ts
type Row = { id: number, meta: { done: boolean } }

function markDone(rows: readonly Row[], id: number): Row[] {
  // ❌ [...rows].forEach(row => { row.meta.done = true }) 会修改原对象
  return rows.map(row => row.id === id
    ? { ...row, meta: { ...row.meta, done: true } }
    : row)
}
```

**验证** · 选中行的新旧 `meta` 引用应不同。原始记录保持原值，未修改行可复用原引用。排序用 `[...rows].sort(compare)`，运行环境支持 ES2023 时也可用 `toSorted`。

| 机制 | 保护范围 | 仍需核对 |
| --- | --- | --- |
| `readonly T[]`、`ReadonlyMap`、`ReadonlySet` | 限制通过当前类型调用修改方法 | 其他别名仍可修改，元素内部也可能可变 |
| `Readonly<T>` | 限制顶层属性赋值 | 嵌套对象的读写权限要另行定义 |
| `as const` | 保留字面量，内联对象属性和数组元组获得只读类型 | 已有变量的可变引用仍能写入 |
| `Object.freeze` | 运行时浅冻结 | 嵌套引用未冻结。递归只读类型不会增加运行时保护 |

## 6. 异步任务与竞态

### 谁负责等待和处理失败

- 🟡 [important] 顺着调用链找到消费 Promise 的位置。允许错误向上层传播。`void save()` 只表示忽略结果，拒绝仍需处理。检查框架事件回调和定时器是否真的等待返回值。
- 🟡 [important] `try { return request() }` 中返回的 Promise 后续拒绝时，本地 `catch` 无法捕获。需要在当前作用域转换错误或等待完成后释放资源时用 `return await request()`。
- 🟡 [important] `forEach` 不等待异步回调。若保存后马上显示成功提示，先模拟单条失败和延迟返回。明确是否允许并发、是否保序以及接口的并发限制。

```ts
type Save = (id: string) => Promise<void>

// ❌ 外层返回时，保存可能尚未结束
function unsafeSave(ids: string[], save: Save) {
  ids.forEach(async id => { await save(id) })
}

// ✅ 假设任务互相独立、批量有限，页面需要逐条显示失败
async function saveBatch(ids: readonly string[], save: Save) {
  return Promise.all(ids.map(async id => {
    try {
      await save(id)
      return { id, status: 'fulfilled' as const }
    } catch (reason) {
      return { id, status: 'rejected' as const, reason }
    }
  }))
}
```

| 业务约定 | 选择 | 失败时的行为 |
| --- | --- | --- |
| 前一步成功后才能继续 | `for...of` 逐项 `await` | 异常向外抛出时，后续任务尚未开始 |
| 结果缺一不可 | `Promise.all` | 首次拒绝使聚合 Promise 拒绝，已启动的任务不会自动取消或回滚 |
| 成功项保留，失败项可重试 | `Promise.allSettled` | 等全部结束，按输入顺序检查 `status`，把失败原因当作未知值处理 |

### 搜索结果倒退或加载提示提前消失

🟡 [important] 取消请求可减少浪费。若服务忽略取消信号、存在缓存回调或正处于异步转换阶段，还需防止过期结果提交。以下示例针对单个搜索框，每个实例独立创建。

```ts
type Search = (query: string, signal: AbortSignal) => Promise<string[]>

function createSearch(search: Search) {
  let active: AbortController | undefined
  const state: { rows: string[], loading: boolean, error: string } = {
    rows: [], loading: false, error: '',
  }

  async function run(query: string) {
    active?.abort()
    const request = new AbortController()
    active = request
    state.loading = true
    state.error = ''
    try {
      const rows = await search(query, request.signal)
      if (active === request) state.rows = rows
    } catch (err) {
      if (active === request) {
        state.error = err instanceof Error ? err.message : '搜索失败'
      }
    } finally {
      if (active === request) {
        active = undefined
        state.loading = false
      }
    }
  }

  function stop() {
    active?.abort()
    active = undefined
    state.loading = false
  }

  return { state, run, stop }
}
```

**验证** · 模拟不响应取消信号的服务。连续搜索 A、B，让 B 先成功，再让 A 成功或失败，页面应保留 B。若 A 先结束且 B 还在等待，加载提示应保持。页面销毁时调用 `stop()`，迟到的结果不能再回写。涉及写操作时另查服务端幂等性，客户端取消无法撤销已提交的变更。

## 7. 模块解析与构建

### 类型检查通过，运行时找不到模块

沿同一条 import 核对 **源码路径 → 类型解析 → 构建产物 → 真实加载器**。必要时用目标包的 `tsc --traceResolution -p tsconfig.json` 查看对应模块的解析记录。

| 场景 | 审查重点 |
| --- | --- |
| Vite、webpack 等打包应用 | 按工具实际能力选择 `moduleResolution: "bundler"`。TS 5.0+ 常配 `module: "ESNext"`，5.4+ 也可用 `"preserve"`。检查具体版本支持的组合。 |
| Node 直接执行产物 | 依据 Node 版本、`package.json` 的 `type`、`.mts` / `.cts` 和输出扩展名判断 ESM/CJS。使用对应的 `NodeNext` 或 `Node16` 配置，注意原生 ESM 相对导入的扩展名。 |
| 项目路径别名 | `paths` 用于 TS 查找模块，通常不会改写输出路径。同步核对打包器、测试运行器、SSR 与声明文件消费方。 |
| 发布库 | 按承诺的使用方式分别验证 ESM、CJS 和类型入口。`exports` 的子路径、通配符与条件顺序都影响匹配。双格式包检查各分支对应的声明格式。 |

### 类型导入和副作用导入

```ts
// 文件中既导出运行时函数 createClient，也导出类型 ClientOptions
import { createClient, type ClientOptions } from './client.js'
import './register.js'

export function start(options: ClientOptions) {
  return createClient(options)
}
```

- 🟡 [important] `verbatimModuleSyntax` 下可以混合导入，纯类型绑定应显式标记 `type`。若初始化依赖副作用，确认只保留 `import type` 后模块是否还会执行。
- 🟡 [important] `isolatedModules` 下检查对环境声明 `const enum` 的引用和仅按文件转译时的行为。检查 Babel、SWC 或打包器实际生成的 JS。
- 🟡 [important] `target` 决定语法降级，`lib` 提供类型声明。二者都不会安装运行时 API。对 `toSorted`、`Promise.withResolvers`、`Symbol.dispose` 等核对支持范围。
- 🟢 [nit] 低频功能可按需 `import()`，同时检查加载失败、重试、默认导出与 SSR。顶层 `await` 会影响依赖方的初始化时机。

**发布前验证** · 在隔离的消费项目中使用打包后的文件，按文档导入主入口和公开子路径。若要求屏蔽内部路径，检查 `"./*"` 是否又把它暴露出来。分别记录类型检查和实际启动结果。

## 8. 类与版本差异

### 基类字段与回调约束

🟡 [important] 检查 `useDefineForClassFields` 与真实转译器。原生类字段初始化时，构造函数体中的赋值可能尚未执行。子类重新声明字段也可能覆盖父类已写入的值。

```ts
interface Client { baseURL: string }

class Api {
  readonly endpoint: string

  constructor(client: Client) {
    this.endpoint = client.baseURL + '/users'
  }
}
```

将依赖构造参数的计算放到赋值顺序明确的位置。若子类仅需细化继承字段的静态类型，确认是否适合 `declare`。对重写方法可结合 `override` 和 `noImplicitOverride` 检查重构遗漏。

```ts
type Animal = { name: string }
type Dog = Animal & { bark(): void }

const dogOnly = (dog: Dog) => dog.bark()
type Handler = { handle: (animal: Animal) => void }

// @ts-expect-error strictFunctionTypes 下只接收 Dog 的处理器不能处理任意 Animal
const invalid: Handler = { handle: dogOnly }
```

在 `strictFunctionTypes` 下，函数属性的参数会按更严格的方向检查，方法声明 `handle(animal: Animal): void` 仍有双变例外。用缺少 `bark` 的合法输入核对实现。库代码的 `in` / `out` 变型注解应与结构推断一致，通常无需手写。

### 版本特性是否解决了当前问题

| 版本 | 检查点 |
| --- | --- |
| 4.9+ | `satisfies` 验证可赋值性并保留表达式的推断结果。上下文仍会影响推断，普通字符串属性可能拓宽。 |
| 5.0+ | `const` 类型参数可保留调用处内联字面量，用只读约束接收元组。已拓宽为 `string[]` 的变量不会恢复成字面量元组。 |
| 5.0+ | 标准装饰器和 `experimentalDecorators` 旧语义的函数签名、元数据和参数装饰器支持不同。迁移依赖注入框架前先核对其要求。 |
| 5.0+ | 枚举统一采用联合枚举模型。字符串枚举与普通字符串字面量联合的赋值规则仍有区别。核实运行时代码是否依赖枚举对象。 |
| 5.2+ | `using` / `await using` 在退出作用域时释放资源。检查运行时支持、`Disposable` / `AsyncDisposable` 的实现及初始化失败路径。异步释放应真正等待关闭完成。 |

```ts
type RouteKey = 'home' | 'orders'
const routes = {
  home: '/',
  orders: '/orders',
} as const satisfies Record<RouteKey, `/${string}`>

function defineTabs<const T extends readonly RouteKey[]>(keys: T): T {
  return keys
}

const tabs = defineTabs(['home', 'orders'])
const first: 'home' = tabs[0]
// @ts-expect-error 未注册的路由键
defineTabs(['settings'])
```

## 9. ESLint 与项目配置

先查目标文件最终匹配的配置，可用项目现有的 `eslint --print-config src/example.ts` 替换为真实路径。核对预设、覆盖规则、忽略范围及类型信息来源。按项目实际启用的级别和 [SKILL.md](../SKILL.md) 定级。

| 检查项 | 容易漏掉的行为 |
| --- | --- |
| `no-explicit-any` 与 `no-unsafe-*` | 前者检查显式写出的 any，后者还能发现来自 JSON、第三方声明或调用链的不安全赋值、访问和返回。 |
| `no-floating-promises` | 检查未等待、未处理的 Promise。某些配置允许 `void`，确认仍有失败处理路径。 |
| `no-misused-promises` | 检查把异步函数传给只消费同步结果的位置，例如 `filter(async …)` 实际会把 Promise 当作真值。 |
| `consistent-type-imports` | 同时检查构建产物是否仍执行必要的初始化。 |
| `@ts-ignore`、`@ts-expect-error`、`eslint-disable` | 核对压制范围和原因。负向类型测试优先用 `@ts-expect-error`，错误消失后会产生新的编译诊断。 |

使用 typescript-eslint v8 的项目，可核对现有扁平配置是否按目标包提供类型信息。下面是可合并的配置片段，假设项目已注册 `@typescript-eslint` 插件和 TypeScript 解析器。

```js
export default [{
  files: ['**/*.{ts,tsx}'],
  languageOptions: { parserOptions: { projectService: true } },
  rules: {
    '@typescript-eslint/no-floating-promises': 'error',
    '@typescript-eslint/no-misused-promises': 'error',
  },
}]
```

检查文件是否属于预期的 tsconfig。`projectService` 与现有 `project` 方案按解析器版本选择其一。`skipLibCheck` 会跳过声明文件内部检查，若依赖升级后出现声明冲突，先查重复版本与类型来源。

## 10. 类型测试与运行时测试

### 让编译器验证公共契约

下面的测试假设[泛型示例](#3-泛型与公共契约)中的 `read` 位于 `read.ts`。将测试纳入项目类型检查，确认 CI 会检查该文件。仅转译 TypeScript 的测试运行器可能忽略类型错误。

```ts
import { read } from './read.js'

const customer = { id: 1, name: 'Ada' }
export const id: number = read(customer, 'id')
export const name: string = read(customer, 'name')

// @ts-expect-error 名称不能赋给数字。若返回值退化为 any，这条指令就会失效
export const invalid: number = read(customer, 'name')

// @ts-expect-error 字段拼写错误必须被拒绝
read(customer, 'nmae')
```

已有 Vitest 时，可用 `expectTypeOf(read(customer, 'id')).toEqualTypeOf<number>()` 检查精确类型，并确认类型测试命令实际运行。负向用例尽量只放一个预期错误，避免其他诊断掩盖回归。

### 让业务代码接受真实的错误输入

下面用 Node 内置测试运行器验证[用户解析函数](#1-api-边界与类型收窄)，假设项目已将它编译为 `user.js` 并启用了 ESM。Vitest 或 Jest 项目可复用同样的输入和断言。

```js
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseUser } from './user.js'

test('用户姓名必须是字符串', () => {
  const valid = { id: 'u1', name: 'Ada' }
  assert.deepEqual(parseUser(valid), valid)
  for (const value of [null, { id: 'u1' }, { id: 'u1', name: 42 }]) {
    assert.throws(() => parseUser(value), TypeError)
  }
})
```

| 变更 | 有效的验证方式 |
| --- | --- |
| API 与错误提示 | 在网络边界使用现有 Mock 或 MSW，覆盖 HTTP 错误、格式错误和取消。调用真实业务代码，断言用户看到的状态。 |
| 并发和重试 | 用可控 Promise 安排顺序。模拟定时器用于防抖、超时和退避，测试结束后恢复计时器和 Mock。 |
| 表单交互 | 在浏览器或 DOM 测试环境中按标签或角色操作，断言请求次数、提交内容和失败后的恢复。 |
| 快照 | 选取小而稳定的输出，固定时间与随机数据。对金额、权限和状态转换写明确断言。 |

## 11. 提交前复核

只核对本次改动涉及的场景。记录已经验证的结果和影响结论的缺口。

**数据与契约**

- [ ] 外部输入经过实际校验，缺失字段、错误类型和空列表均有可预期行为。
- [ ] 更新接口区分保留、清空和覆盖，实际发出的字段符合契约。
- [ ] 泛型保留调用方需要的推断，合法调用通过，错误调用被拒绝。
- [ ] 新增联合成员后，相关渲染、转换和错误分支都已覆盖。

**异步与状态**

- [ ] 编辑、排序和撤销操作保留需要隔离的原始数据。
- [ ] 保存完成提示与真实完成时机一致，失败方有明确的处理者。
- [ ] 乱序返回、取消和卸载不会写回过期数据或关闭新请求的加载提示。

**工程与结论**

- [ ] 核对目标包生效的 tsconfig、ESLint 和运行时版本。
- [ ] 别名、导出路径与类型入口在实际消费环境可用。
- [ ] 类型检查和运行时测试分别覆盖对应的回归风险。
- [ ] 每条发现能定位到本次变更，有触发条件、影响、修复方向和验证方法。

**审查意见示例**（示意位置）

> 🟡 [important] `profile.ts:42` 把账户对象直接赋给 `ProfileUpdate`。输入含 `role` 时，`JSON.stringify` 仍会发送该字段，导致只接受姓名的接口拒绝更新。建议显式构造 `{ name: account.name }`，并在请求测试中断言提交体仅含 `name`。

## 官方资料

- 类型系统 · [收窄](https://www.typescriptlang.org/docs/handbook/2/narrowing.html) · [泛型](https://www.typescriptlang.org/docs/handbook/2/generics.html) · [条件类型](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html) · [映射类型](https://www.typescriptlang.org/docs/handbook/2/mapped-types.html)
- 工程配置 · [TSConfig](https://www.typescriptlang.org/tsconfig/) · [模块解析](https://www.typescriptlang.org/docs/handbook/modules/reference.html) · [typescript-eslint 类型检查](https://typescript-eslint.io/getting-started/typed-linting/) · [Vitest 类型测试](https://vitest.dev/guide/testing-types.html)
- 版本说明 · [4.9](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-9.html) · [5.0](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html) · [5.2](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-2.html) · [5.4](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-4.html)
