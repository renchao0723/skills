# Vue 3 审查指南

先核对目标包锁定的 Vue、SFC 编译器、构建插件和项目规则。沿本次变更从调用方追到渲染结果，按 [SKILL.md](../SKILL.md) 报告位置、证据、原因和建议。缺少关键证据时写明待确认的条件。

| 级别 | 判定依据 | 示例 |
| --- | --- | --- |
| 🔴 [must-fix] 阻塞合并 | 已证实违反项目强制规则，或会造成严重后果 | 递归更新卡死、跨请求串用用户数据 |
| 🟡 [important] 应当修复 | 具体操作会触发错误行为或资源浪费 | 旧请求覆盖新结果、切换页面后重复订阅 |
| 🟢 [nit] 可选优化 | 行为正确，有明确的维护或性能收益 | 提取重复派生逻辑、减少不必要的计算 |

## 按问题查找

| 改动或现象 | 先看这里 |
| --- | --- |
| 值变了，界面没变 | [1. 响应性与计算属性](#1-响应性与计算属性) · [4. Composables](#4-composables) |
| 表单回显、取消编辑、父子通信 | [2. Props 与 Emits](#2-props-与-emits) · [6. 组件通信与注入](#6-组件通信与注入) |
| 快速切换后数据错乱，离开页面仍有请求 | [3. Watchers](#3-watchers) · [5. 生命周期与资源释放](#5-生命周期与资源释放) |
| 编译行为变化、服务端渲染或升级 | [7. 版本差异与迁移](#7-版本差异与迁移) · [9. 状态管理与性能](#9-状态管理与性能) |
| 列表错位、加载慢、白屏 | [8. 组件结构与模板](#8-组件结构与模板) · [10. 路由、国际化与错误处理](#10-路由国际化与错误处理) |
| 准备提交意见 | [11. 验证与复核](#11-验证与复核) · [官方资料](#官方资料) |

示例中的 ❌ 和 ✅ 表示当前场景下的错误与修正。短片段省略通用导入和业务函数，成对示例分别使用。

## 1. 响应性与计算属性

### 解构后，哪些值还能更新

🟡 [important] 先问调用方需要初始值还是最新值。只读一次的初始化参数可以保留快照。

```ts
const state = reactive({ count: 1, user: { name: 'A' } })
const { count, user } = state
const current = toRef(state, 'count')

state.count++
state.user.name = 'B'
state.user = { name: 'C' }

console.log(count, current.value)        // 1, 2
console.log(user.name, state.user.name)  // B, C
```

- **基本类型**在解构时取值。持续读取用 `state.count`、`toRef`，批量解构可用 `toRefs`。
- **嵌套代理**仍可跟踪原对象的内部修改。原属性替换后，旧变量仍指向原对象。需要整体替换时可用 `ref` 并更新 `.value`。
- **解包位置**会影响脚本写法。深层 `reactive` 对象的普通属性会解包 ref，响应式数组元素或 Map 值中的 ref 仍需 `.value`。基本类型用 `ref`。

### 排序后原列表也变了

🔴 [must-fix] getter 写回自身依赖并引发循环更新。🟡 [important] getter 原地修改共享数据，影响其他视图。

```ts
const prices = ref([3, 1, 2])
// ❌ 读取排序结果会重排原数组
const unsafe = computed(() => prices.value.sort((a, b) => a - b))
// ✅ 先复制再排序，原列表保留录入顺序
const sorted = computed(() => [...prices.value].sort((a, b) => a - b))
```

用 computed 表达派生值。将请求、写入等副作用放入事件处理函数或 watcher。可写 computed 的 setter 可以提交修改。若 getter 只读 `Date.now()` 这类普通值，时间经过本身不会使缓存失效。

## 2. Props 与 Emits

### 取消编辑后父页面也变了

- 🔴 [must-fix] 给只读 prop 直接赋值，如 `props.title = text`，无法按组件约定提交更新。
- 🟡 [important] `props.user.name = text` 会写入父级传入的对象。可取消的表单应隔离草稿。双方约定实时共享时，核对调用方期望后再定级。

下面的编辑器只修改姓名。父级在保存时更新用户，切换用户时通过 `:key="user.id"` 重建草稿。

```vue
<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ user: { id: string, name: string } }>()
const emit = defineEmits<{ save: [id: string, name: string] }>()
const draft = ref(props.user.name)
</script>

<template>
  <form @submit.prevent="emit('save', props.user.id, draft)">
    <label>姓名 <input v-model="draft" /></label>
    <button type="button" @click="draft = props.user.name">取消</button>
    <button type="submit">保存</button>
  </form>
</template>
```

**验证** · 编辑 A 后取消，父级数据不变。切到 B 再保存，事件只带 B 的 ID 和当前姓名。若同一用户会收到后台刷新，先明确未保存草稿的保留策略。

### 类型、默认值与双向绑定

| 检查点 | 判断方法 |
| --- | --- |
| 必填项与事件 | 对照调用方传值、模板空态、事件名和载荷。`defineProps<T>`、`defineEmits<T>` 提供静态约束，外部数据仍需运行时校验。 |
| 对象和数组默认值 | `withDefaults(defineProps<Props>(), { items: () => [] })` 按实例创建数组。3.5+ 直接解构可写 `const { items = [] } = defineProps<Props>()`，类型为 `items?: string[]`。 |
| 命名模型 | `v-model:title` 配对 `title` 与 `update:title`。手写 prop 和 emit 仍有效。子组件有默认值且父级绑定为 `undefined` 时，检查初次显示和提交值是否一致。 |

Vue 3.4+ 可用多个 `defineModel`。下面的父级使用 `v-model:title.capitalize` 和 `v-model:published`，修饰符只作用于标题。

```vue
<script setup lang="ts">
const [title, modifiers] = defineModel<string, 'capitalize'>('title', {
  required: true,
  set(value: string): string {
    return modifiers.capitalize ? value.charAt(0).toUpperCase() + value.slice(1) : value
  },
})
const published = defineModel<boolean>('published', { required: true })
</script>

<template>
  <label>标题 <input v-model="title" /></label>
  <label><input type="checkbox" v-model="published" /> 已发布</label>
</template>
```

## 3. Watchers

### 监听源和执行时机

| 需求 | 推荐写法与边界 |
| --- | --- |
| 只监听指定字段 | `watch(() => state.count, cb)`。直接传入数字 `state.count` 会丢失依赖。多个来源可用 `watch([page, () => props.query], cb)`，其中 `page` 为 ref。 |
| 自动收集依赖 | `watchEffect` 默认立即执行，只追踪同步阶段读取的值。异步函数首次 `await` 后才读取的字段不会被收集。 |
| 监听数组 | 对 `reactive` 数组直接调用 `watch` 默认深度监听。`watch(() => state.items, cb)` 默认只跟踪替换。3.5+ 增删与替换可用 `deep: 1`，旧版可用 `deep: true` 或监听具体字段。 |
| 对比前后值 | 深度监听遇到原地修改时，`newValue` 和 `oldValue` 可能指向同一对象。需要差异时选取原始字段或保留独立快照。 |
| 首次、单次与 DOM | 首次也取数用 `immediate: true`，3.4+ 首次变化后停止用 `once: true`。读取本组件更新后的 DOM 用 `flush: 'post'` 或 `watchPostEffect`。 |

🔴 [must-fix] 回调持续改变被监听的值且没有退出条件。检查写回前后的值，纯派生关系可改为 computed。对批量修改慎用 `flush: 'sync'`，同步回调不会批处理。

### 请求先发后到

🟡 [important] A 请求尚未结束就切换到 B。即便成功分支有保护，旧请求的 `catch` 或 `finally` 仍可能显示错误或提前关闭 B 的加载提示。

```ts
// ❌ 谁最后完成，谁就覆盖页面
watch(userId, async id => {
  user.value = await fetchUser(id)
}, { immediate: true })
```

```ts
// ✅ 每次执行产生独立的失效标记。此页面要求切换时清空旧用户
watch(userId, async (id, _, onCleanup) => {
  let stale = false
  onCleanup(() => { stale = true })
  user.value = null
  error.value = null
  loading.value = true
  try {
    const result = await fetchUser(id)
    if (!stale) user.value = result
  } catch (err) {
    if (!stale) error.value = err
  } finally {
    if (!stale) loading.value = false
  }
}, { immediate: true })
```

- **取消请求** · 请求库支持 `AbortSignal` 时，可在清理函数里同时调用 `controller.abort()`。取消属于预期行为。若还有手动刷新入口，确保它和自动请求共用同一套过期判断。
- **注册时机** · Vue 3.5+ 的 `onWatcherCleanup` 必须在同步阶段、首次 `await` 前调用。回调参数 `onCleanup` 仍受支持，尽早注册可以避免错过本次失效。
- **验证** · 控制两个 Promise 的完成顺序。B 先完成，再让 A 成功或失败，页面应保留 B 的结果。A 先结束且 B 仍等待时，加载提示应保持可见。

## 4. Composables

### 参数需要跟随父级变化吗

🟡 [important] 查看函数签名和读取位置。传入 getter 后，接收方也要在 computed、watch 或 watchEffect 内部读取。只在初始化时执行一次 `toValue` 仍会保留初值。

```ts
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

function useProfilePath(id: MaybeRefOrGetter<string>) {
  return computed(() => '/users/' + encodeURIComponent(toValue(id)))
}

// props.userId 是字符串，父组件会从 A 切到 B
const initial = useProfilePath(props.userId)       // ❌ 仍为 /users/A
const current = useProfilePath(() => props.userId) // ✅ 变为 /users/B
```

- **返回值** · 要支持解构，可返回包含 ref 的普通对象，如 `{ data, error, reload }`。返回 `data.value` 无法跟随整个值的替换。
- **手动刷新** · 若 `useFetch` 同时监听 URL 并暴露 `reload`，可让刷新按钮递增 `revision`，用 `watch([() => toValue(url), revision], …)` 统一执行[请求清理](#请求先发后到)。
- 🟢 [nit] 多个组件共享状态逻辑或副作用管理时考虑抽取 `useXxx`。纯数据转换可保留为普通函数。

### 监听目标会被替换吗

🟡 [important] 挂载时给 A 绑定监听，卸载时再读 `target.value` 可能得到 B 或 `null`。清理函数要保存注册时的节点和回调。

```ts
import { watch, type Ref } from 'vue'

function usePanelScroll(target: Ref<HTMLElement | null>, onScroll: EventListener) {
  return watch(target, (node, _, onCleanup) => {
    if (!node) return
    node.addEventListener('scroll', onScroll)
    onCleanup(() => node.removeEventListener('scroll', onScroll))
  }, { immediate: true })
}
```

**验证** · 将模板 ref 从 A 切到 B。滚动 A 不再触发回调，滚动 B 只触发一次。停止监听后两个节点均不触发。

## 5. 生命周期与资源释放

| 资源 | 何时释放 | 容易遗漏的情况 |
| --- | --- | --- |
| 同步创建的 watcher | 在 `setup` 或其同步调用的 composable 中，随组件作用域停止 | watcher 停止后，已经启动的异步任务仍需处理过期结果 |
| 在定时器或异步回调中新建的 watcher | 通常需要手动停止，或在受控的作用域中创建 | 组件可能在创建前已卸载。优先同步注册，再按条件执行 |
| 事件、定时器、WebSocket | 由创建方在 `onUnmounted` 或 `onScopeDispose` 中释放 | 跨组件共享连接应由所有者关闭，单个订阅者退出只取消自己的订阅 |
| 多个关联的响应式副作用 | `scope.run(...)` 收集同步创建的副作用。用 `effectScope(true)` 创建的独立作用域需要显式 `scope.stop()` | 普通外部资源仍需注册对应的释放函数 |

### KeepAlive 下的轮询

🟡 [important] 被缓存的页面离开时会停用。若业务要求隐藏后停止轮询，仅在卸载时清理就太晚。以下代码放在被缓存的组件内，首次挂载也会触发 `onActivated`。

```ts
let timer: ReturnType<typeof setInterval> | undefined
onActivated(() => {
  timer = setInterval(refreshData, 30_000)
})
onDeactivated(() => {
  clearInterval(timer)
  timer = undefined
})
```

`include` 和 `exclude` 匹配组件名，`max` 限制缓存实例数。反复切换标签页，确认隐藏期间没有新轮询、返回后只有一份定时器。清除定时器不会取消在途请求。另查缓存淘汰后是否能正确恢复页面。

## 6. 组件通信与注入

- 🟡 [important] **公开方法** · `<script setup>` 默认不暴露内部绑定。父组件调用子组件方法时，核对 `defineExpose({ focus })` 是否在顶层 `await` 之前执行。挂载前和 `v-if` 移除节点后，模板 ref 可能为 `null`。
- 🟡 [important] **属性与事件透传** · 包装输入框时，追踪 `disabled`、`aria-*` 和监听器落在哪个元素。多根组件要明确透传目标。一次点击触发两次时，检查原生事件透传和主动 emit 是否重复。
- 🟡 [important] **跨层共享** · 提供方和消费方共享同一个 `InjectionKey<T>`。检查缺少提供方的处理、同名注入的最近祖先以及数据是否需要随父级变化。需要集中写入时可提供 `readonly(state)` 和更新函数。
- 🟢 [nit] 父级负责展示、子级提供数据时可用作用域插槽。若已有事件总线，检查重复挂载后订阅是否成倍增加。

下面的输入框由父组件提供 `aria-label` 等属性。Vue 3.5+ 的 `useTemplateRef` 接受与模板匹配的字符串键。3.5 之前可用 `const input = ref<HTMLInputElement | null>(null)` 与同名 `ref="input"` 配对。

```vue
<script setup lang="ts">
import { useTemplateRef } from 'vue'

defineOptions({ inheritAttrs: false })
const field = useTemplateRef<HTMLInputElement>('input')
defineExpose({ focus: () => field.value?.focus() })
</script>

<template>
  <div class="field">
    <input ref="input" v-bind="$attrs" />
  </div>
</template>
```

## 7. 版本差异与迁移

| 版本 | 会改变审查结论的行为 |
| --- | --- |
| 3.3+ | 支持 `toValue`、`defineOptions` 和具名元组形式的 `defineEmits`。在 3.3、3.4 中需核查是否启用了实验性的响应式 props 解构。 |
| 3.4+ | `defineModel` 稳定，`watch` 支持 `once`。computed 结果不变时可减少下游触发，反复创建新对象则会改变引用。 |
| 3.5+ | 直接解构 `defineProps()` 默认保持响应性。新增 `useTemplateRef`、`useId`、`onWatcherCleanup`、数字深度监听和 `Teleport defer` 等能力。 |

### 同一个变量，为什么传入 watch 后不再更新

Vue 3.5+ 的编译器会在同一 `<script setup>` 内改写直接解构的 prop 读取。先保存 `props` 再执行 `const { id } = props` 不触发该转换。将字符串传给函数只会传当前值。

```vue
<script setup lang="ts">
import { watch } from 'vue'

const { id, tags = [] } = defineProps<{ id: string, tags?: string[] }>()
const emit = defineEmits<{ changed: [id: string] }>()

// ❌ watch(id, ...) 会传入当前字符串，编译器会提示使用 getter
watch(() => id, next => emit('changed', next))
</script>

<template>
  <span>{{ id }} · {{ tags.length }}</span>
</template>
```

### 服务端渲染与迁移

- 🟡 [important] 服务端和客户端首屏应生成一致的结构。浏览器 API 放在客户端分支或 `onMounted`，检查随机数、时区和无效 HTML 导致的水合差异。表单可用 `const id = useId()` 关联 `<label :for="id">` 与 `<input :id="id">`。
- 🟡 [important] `<Teleport defer to="#modals">` 的目标可以稍后出现在**同一次挂载或更新周期**。若目标等待接口返回才创建，应协调双方渲染时机。
- 🟡 [important] 从 Vue 2 迁移时，核对兼容构建、`Vue.set` / `Vue.delete`、实例事件 API、过滤器、`$listeners` 和旧插槽语法。Options API 的 `beforeDestroy` / `destroyed` 改为 `beforeUnmount` / `unmounted`，组合式 API 对应 `onBeforeUnmount` / `onUnmounted`。

## 8. 组件结构与模板

### 列表重排后草稿跟错记录

🟡 [important] 重点检查含输入框、焦点或局部状态的列表。key 要在同级唯一，并在插入、筛选、排序后仍能标识同一条记录。将索引拼进复合 key 仍会随位置变化。

```vue
<!-- ❌ 在头部插入一行后，第一个编辑器可能保留上一条记录的草稿 -->
<RowEditor v-for="(row, i) in rows" :key="i" :row="row" />

<!-- ✅ 每条业务记录拥有稳定的组件实例 -->
<RowEditor v-for="row in rows" :key="row.id" :row="row" />
```

- **验证** · 编辑第二行但不提交，向首行插入新记录，再排序。草稿应始终属于原 ID。
- **条件渲染** · 同一元素上 `v-if` 优先于 `v-for`，此时循环变量尚不可用。逐项筛选可用 computed，或在外层 `<template v-for>` 上放 key，再在内部写 `v-if`。整组显隐放到循环外。
- **事件** · 表单同时绑定按钮点击与提交时检查一次操作是否请求两次。可统一用 `@submit.prevent`，非提交按钮设 `type="button"`。检查键盘提交和重复点击。

### 内容渲染与组件边界

- 🔴 [must-fix] 不可信内容未经净化进入 `v-html`。纯文本用插值。确需富文本时，检查最终渲染前是否执行了适用的 HTML 净化，以及翻译插值是否引入不可信内容。
- 🟡 [important] 动态组件 `<component :is>` 收到未知名称时，核对预期的空态与回退界面。
- 🟢 [nit] 复杂模板表达式可提取为 computed 或事件方法。按职责、复用与测试需求拆分组件，命名和 API 风格遵循项目约定。

## 9. 状态管理与性能

### Pinia 与 SSR

- 🔴 [must-fix] 服务端复用模块级用户状态造成跨请求数据泄漏。检查每次请求是否创建独立应用与 Pinia 实例，在组件外取 store 时是否使用当前请求的实例。用两个不同身份的并发请求核对最终 HTML 与序列化状态。
- 🟡 [important] Pinia 支持直接修改 state 和 `$patch`。如果直接赋值绕过业务校验或漏掉关联更新，指出具体后果并建议复用 action。
- 🟡 [important] 直接解构 store 的基本类型状态或 getter 会保留当前值。解构状态用 `storeToRefs`，action 可以直接解构。

```ts
const cart = useCartStore()
const { total: initialTotal } = cart    // ❌ 数字快照
const { total } = storeToRefs(cart)     // ✅ total.value 会随购物车变化
const { removeItem } = cart             // ✅ action 已绑定到 store
```

### 先确定慢在哪里

| 现象 | 需要的证据 | 可选处理 |
| --- | --- | --- |
| 首屏下载慢 | 构建产物、网络瀑布图中出现低频图表或整套组件库 | 动态导入、按需加载，验证首次打开时的等待体验 |
| 列表滚动卡顿 | 实际渲染的 DOM 数量、长任务、单行渲染成本 | 分页或虚拟滚动，测量同一数据集下的耗时 |
| 修改一行导致大面积更新 | Vue Devtools 或性能记录显示无关行重复渲染 | 稳定传入的 props，再评估 `v-memo` |
| 大型不可变数据读取慢 | 大量嵌套属性访问与代理跟踪开销 | `shallowRef` 配合根值替换，检查是否依赖深层写入 |

🟡 [important] `v-memo` 遗漏渲染依赖会留下旧内容。若同一 ID 的记录可被替换，只比较选中状态就可能错过数据变化。`v-once` 仅适用于后续无需更新的内容。

```vue
<!-- 假设界面只依赖名称和选中状态 -->
<li v-for="row in rows" :key="row.id"
    v-memo="[row.name, row.id === selectedId]">
  {{ row.name }} {{ row.id === selectedId ? '已选' : '' }}
</li>
```

🟢 [nit] 若确有深层跟踪开销，先确认更新方式。`shallowReactive` 只追踪根属性，`markRaw` 可让指定对象跳过代理转换。

```ts
const rows = shallowRef([{ id: 1, done: false }])
// ❌ 此例中的普通嵌套对象不会触发 shallowRef 更新
rows.value[0].done = true
// ✅ 以新数组提交修改
rows.value = rows.value.map(row => row.id === 1 ? { ...row, done: true } : row)
```

若外部库必须原地修改数据，可在修改结束后用 `triggerRef(rows)` 通知直接依赖该 ref 的副作用。若子组件只收到同一对象引用，仍需核实其 props 能否触发更新。

### 固定行高的虚拟列表

项目已有 VueUse 时，可用 `useVirtualList` 限制渲染范围。下例每行实际占用 48px。若文本换行或外边距改变行高，先修正测量方式。列表规模本身不足以判定需要虚拟滚动。

```vue
<script setup lang="ts">
import { toRef } from 'vue'
import { useVirtualList } from '@vueuse/core'

const props = defineProps<{ rows: { id: string, name: string }[] }>()
const { list, containerProps, wrapperProps } = useVirtualList(
  toRef(props, 'rows'),
  { itemHeight: 48 },
)
</script>

<template>
  <div v-bind="containerProps" style="height: 384px">
    <div v-bind="wrapperProps">
      <div v-for="{ data } in list" :key="data.id" style="height: 48px">
        {{ data.name }}
      </div>
    </div>
  </div>
</template>
```

**验证** · 滚到末尾后筛选到只剩一行，再清空筛选。检查滚动位置、首尾记录、键盘焦点和卸载后需保留的行内草稿。

### 异步组件

```ts
const AsyncChart = defineAsyncComponent({
  loader: () => import('./HeavyChart.vue'),
  loadingComponent: LoadingSpinner,
  errorComponent: LoadError,
  delay: 200,
  timeout: 10_000,
})
```

- 🟢 [nit] `delay` 控制加载提示出现的时间，`timeout` 决定何时进入超时错误态。数值按产品体验设置。SSR 可为低优先级组件评估 Vue 3.5+ 的延迟水合。
- 🟡 [important] 若父级 `<Suspense>` 接管异步依赖，组件自身的加载与错误选项可能不生效。`#fallback` 负责等待状态，失败需另查祖先组件的错误处理。模拟离线与重试，确认页面可恢复。

## 10. 路由、国际化与错误处理

### 同一路由复用组件

🟡 [important] 从 `/users/1` 切到 `/users/2` 可能复用组件。仅依赖 `onMounted` 会漏掉参数更新。把路由参数作为[第 3 节](#请求先发后到)的监听源，同时处理首次加载和后续变化。

```ts
// 假设路由为 /users/:id，id 是单段必填参数
const route = useRoute()
const userId = computed(() => route.params.id)
```

将值传给只接收字符串的接口前，结合路由类型或运行时检查缩小类型范围。可选参数和可重复参数须处理缺省值或数组。若业务要求在导航完成前决定是否允许切换，可用 `onBeforeRouteUpdate`，另行覆盖首次进入场景。

### 导航与页面恢复

- 🟡 [important] Vue Router 4 守卫可返回放行、取消或重定向结果。使用 `next` 的分支应恰好调用一次。核对鉴权失败、登录页自跳转与异常路径。
- 🟡 [important] 路由组件用 `component: () => import('./UserPage.vue')` 懒加载。页面内部的异步组件可用 `defineAsyncComponent`。检查分包下载失败时 `router.onError` 或现有机制如何提示和恢复。
- 🔴 [must-fix] 外部输入未经校验即可控制站外跳转目标时，核对最终跳转 API、协议与允许的目标站点。仅凭 `router.push` 接收用户输入无法判定会离开本站。
- 🟡 [important] 多语言页面核对翻译键、缺失回退、复数和变量插值。含链接的翻译可用组件插值。检查局部 `onErrorCaptured`、全局 `app.config.errorHandler` 是否漏报或重复上报，错误界面应允许用户恢复。

## 11. 验证与复核

优先使用项目已有的 `vue-tsc`、ESLint、组件测试和端到端测试。按变更选择验证场景，只报告实际执行过的结果。测试中可用 `nextTick` 等待 Vue 刷新，用可控 Promise 安排请求返回次序，用模拟定时器验证轮询。

### 数据与组件

- [ ] 新语法与项目运行时、编译器和构建插件兼容。
- [ ] 整体替换、解构和跨函数传参后，界面仍能读到最新值。
- [ ] 多实例的默认数组互不影响。输入、取消、提交、切换记录后父子数据符合约定。
- [ ] 事件只触发一次，透传属性、公开方法和注入缺失时的行为符合调用方预期。

### 异步与生命周期

- [ ] 快速切换、手动刷新和乱序失败不会覆盖最新数据、错误或加载状态。
- [ ] 节点替换、停用、再激活和卸载后，监听器与定时器数量符合预期。
- [ ] 参数切换、导航取消和加载失败都有可观察的处理结果。
- [ ] SSR 请求互相隔离，首屏内容与表单 ID 在水合前后一致。

### 渲染与结论

- [ ] 插入、删除和重排后，焦点与草稿仍属于正确记录。
- [ ] 富文本、国际化插值和站外跳转已核对数据来源与最终使用位置。
- [ ] 性能建议有实际开销依据，给出可重复的验证步骤。
- [ ] 每条发现定位到本次改动，说明触发条件、用户影响、修复方向和验证缺口。

**审查意见示例**（示意位置）

> 🟡 [important] `UserPanel.vue:42` 的 `finally` 无条件执行 `loading.value = false`。从 A 快速切到 B，在 B 等待期间让 A 先结束，B 的加载提示就会提前消失。建议在清理回调中标记旧请求失效，并在成功、失败和结束分支都检查该标记。补一条让 A 先结束、B 继续等待的测试。

## 官方资料

- Vue 核心 · [响应式基础](https://cn.vuejs.org/guide/essentials/reactivity-fundamentals.html) · [侦听器](https://cn.vuejs.org/guide/essentials/watchers.html) · [组合式函数](https://cn.vuejs.org/guide/reusability/composables.html) · [进阶响应性 API](https://cn.vuejs.org/api/reactivity-advanced.html)
- 版本与组件 · [script setup](https://cn.vuejs.org/api/sfc-script-setup.html) · [组合式 API 辅助函数](https://cn.vuejs.org/api/composition-api-helpers.html) · [Teleport](https://cn.vuejs.org/guide/built-ins/teleport.html) · [KeepAlive](https://cn.vuejs.org/guide/built-ins/keep-alive.html)
- 工程实践 · [异步组件](https://cn.vuejs.org/guide/components/async.html) · [SSR](https://cn.vuejs.org/guide/scaling-up/ssr.html) · [Pinia 状态](https://pinia.vuejs.org/core-concepts/state.html) · [路由懒加载](https://router.vuejs.org/guide/advanced/lazy-loading.html) · [VueUse 虚拟列表](https://vueuse.org/core/useVirtualList/)
