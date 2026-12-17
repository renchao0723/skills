# React 19 审查指南

先核对目标包的 `react`、`react-dom`、类型声明、Hooks lint 插件和框架版本。沿用户操作追踪渲染、提交与清理，按 [SKILL.md](../SKILL.md) 给出位置、证据、影响和建议。

🔴 [must-fix] 阻塞合并 · 🟡 [important] 应当修复 · 🟢 [nit] 可选优化

## 按问题查找

| 现象 | 从这里开始 |
| --- | --- |
| 输入丢失、列表错位、页面多出一个 0 | [组件身份与 JSX](#1-组件身份与-jsx) · [状态更新](#2-状态更新) |
| 重复请求、旧结果、卸载后继续订阅 | [Hooks 与副作用](#3-hooks-与副作用) · [请求竞态](#4-请求竞态) |
| 输入卡顿、首屏慢 | [性能与并发渲染](#5-性能与并发渲染) |
| 升级、提交表单、服务端渲染 | [React 19 版本差异](#6-react-19-版本差异) · [表单与 Actions](#7-表单与-actions) · [服务端与错误边界](#8-服务端与错误边界) |
| 准备提交意见 | [测试与复核](#9-测试与复核) · [官方资料](#官方资料) |

以下代码块独立阅读。评审先看可观察的行为变化，组件行数、嵌套层数和 API 偏好只作为阅读线索。

## 1. 组件身份与 JSX

### 排序后草稿属于谁

🟡 [important] React 根据组件在树中的位置、类型与 key 决定是否复用状态。含输入、焦点或展开状态的列表尤其需要核对身份。

```tsx
type Row = { id: string, title: string }

function Rows({ rows }: { rows: Row[] }) {
  // ❌ 下标作 key 时，头部插入记录可能导致旧草稿显示在其他行
  return rows.map(row => (
    <label key={row.id}>
      {row.id}
      <input defaultValue={row.title} />
    </label>
  ))
}
```

**验证** · 修改第二行但不保存，向首行插入记录，再反向排序。草稿应跟随原 ID。若服务器刷新后要同步更新已有输入框，还要检查受控值或草稿合并策略，`defaultValue` 只负责初始化。

| 触发条件 | 判断依据 |
| --- | --- |
| 父级更新时清空输入 | 检查是否在父组件函数里定义了新的组件类型，或 key 使用了随机值。将子组件定义移到模块作用域。 |
| 从用户 A 切到 B，仍看见 A 的草稿 | 要重置整棵编辑器时可用 `<Editor key={user.id} />`。保留多个草稿时按 ID 分开存储。 |
| 一个列表项需要多个并列节点 | key 放在 map 直接返回的元素上，可用 `<Fragment key={id}>`。简写 `<>` 无法传 key。 |
| JSX 条件位置显示 0 | `count && <Badge />` 在 count 为 0 时返回数字。按语义写成 `count > 0 && <Badge />`。 |

🟢 [nit] 组件同时承担无关交互、订阅与展示时可按职责拆分。JSX 把小写标签解析为宿主元素。中间层仅透传展示内容时可考虑 children，复杂分支可提取具名变量。

## 2. 状态更新

### 同一回调里更新两次却只增加一次

事件处理器读取当前渲染的状态快照。若同一回调基于旧值多次计算，队列中的替换操作可能写入相同结果。

```tsx
import { useState } from 'react'

function Counter() {
  const [count, setCount] = useState(0)

  function addTwo() {
    // ❌ 连续两次 setCount(count + 1) 都使用当前快照
    setCount(n => n + 1)
    setCount(n => n + 1)
  }

  return <button onClick={addTwo}>数量 {count}</button>
}
```

**验证** · 一次点击后从 0 变为 2，再次点击变为 4。更新函数应保持纯净。直接使用事件提供的新值时可写 `setValue(next)`。

### 父级与子级看到不同数据

🟡 [important] 修改原对象再传回同一引用，可能让 React 跳过更新，也可能污染之前的快照。数组浅拷贝后仍要检查嵌套对象。

```ts
type Task = { id: string, meta: { done: boolean } }

function complete(tasks: readonly Task[], id: string) {
  return tasks.map(task => task.id === id
    ? { ...task, meta: { ...task.meta, done: true } }
    : task)
}
```

- 断言原记录不变、目标行获得新引用、未修改行可复用。Immer 的草稿允许在受控范围内使用赋值语法。
- 可从 props 和 state 求出的筛选结果在渲染时计算。几个字段互斥时，考虑判别联合或 reducer，避免同时显示成功与失败。
- 若要求刷新、后退或分享后恢复筛选条件，核对 URL 与本地状态的同步方向。跨层共享时明确谁拥有写权限。

## 3. Hooks 与副作用

### 哪些调用可以放在条件中

🔴 [must-fix] 常规 Hook 在循环、条件分支、提前返回之后或事件回调中执行，导致调用顺序变化或非法调用。将 Hook 保持在函数组件或自定义 Hook 顶层，按需把条件放进回调。

**React 19 例外** · `use(resource)` 可以在条件和循环中读取，仍须在组件或 Hook 内调用，不能包在 `try/catch` 中。等待中的 Promise 交给 Suspense，拒绝交给错误边界或上游处理。避免在客户端渲染时反复创建新的 Promise。

```tsx
import { use } from 'react'

function Details({ open, text }: { open: boolean, text: Promise<string> }) {
  if (!open) return null
  return <p>{use(text)}</p>
}
```

### 订阅为什么越来越多

🟡 [important] 列出 Effect 读取的 props、state 和组件内函数。依赖缺失会沿用旧闭包，依赖每次渲染新建的对象又可能触发反复重连。让资源的创建与清理使用同一实例。

```tsx
import { useEffect } from 'react'

type Chat = { join(room: string): () => void }

function useRoom(chat: Chat, room: string, enabled: boolean) {
  useEffect(() => {
    if (!enabled) return
    const leave = chat.join(room)
    return () => leave()
  }, [chat, room, enabled])
}
```

**验证** · 从房间 A 切到 B，A 应退出且 B 只有一份订阅。关闭或卸载后订阅数归零。开发环境根级 StrictMode 可能额外执行一次初始化与清理，核实最终资源数量，避免用 ref 跳过检查。

| 目的 | 审查方式 |
| --- | --- |
| 用户点击提交 | 从事件或 Action 发起。排查挂载与依赖变化是否重复触发写入。 |
| 与外部系统同步 | 用 Effect 处理订阅、计时器和非 React 控件。持有资源或需要撤销时才要求清理。 |
| 读取外部可变状态 | 使用 `useSyncExternalStore` 时检查订阅解除、快照稳定性及 SSR 初始快照。 |
| 首帧绘制前测量布局 | 有可见闪动时评估 `useLayoutEffect`，同步测量会阻塞绘制。 |

## 4. 请求竞态

🟡 [important] 快速切换详情时，旧请求的成功、错误及加载状态都可能覆盖新页面。已有框架加载器或查询库时先核对缓存键、取消语义与重试策略。

以下 Hook 假设 `load` 的引用稳定，并由调用方处理 HTTP 状态和[响应校验](typescript-review.md#1-api-边界与类型收窄)。把请求 ID 放进结果可避免切换后的第一帧显示其他记录。

```tsx
import { useEffect, useState } from 'react'

type Load = (id: string, signal: AbortSignal) => Promise<string>
type Result =
  | { id: string, kind: 'ready', name: string }
  | { id: string, kind: 'error', message: string }

function useProfile(id: string, load: Load) {
  const [result, setResult] = useState<Result | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    async function refresh() {
      try {
        const name = await load(id, signal)
        if (!signal.aborted) setResult({ id, kind: 'ready', name })
      } catch {
        if (!signal.aborted) {
          setResult({ id, kind: 'error', message: '读取失败，请重试' })
        }
      }
    }

    void refresh()
    return () => controller.abort()
  }, [id, load])

  return result?.id === id ? result : { kind: 'loading' as const }
}
```

该例允许回到同一 ID 时复用上次结果。若每次进入都必须清空，按请求轮次区分状态，或用 key 重建组件。

**验证** · 模拟忽略取消信号的服务。先发 A 再发 B，让 B 先成功，随后让 A 成功或失败。页面应保留 B。再让 A 在 B 等待时结束，确认页面仍在等待 B。取消请求无法撤回服务端已完成的写入。

## 5. 性能与并发渲染

| 现象 | 先收集的证据 | 有依据时的改法 |
| --- | --- | --- |
| 每次输入整页更新 | Profiler 中哪些组件提交、耗时多少、哪些 props 改变 | 将输入状态下移，拆分更新频率不同的 Context，检查消费者范围 |
| `memo` 子组件反复渲染 | 对象、数组、函数引用是否每次变化，是否直接订阅 Context | 缩小 props，必要时稳定引用。自定义比较函数也要处理闭包变化 |
| 滚动列表卡顿 | 实际 DOM 数量、行内渲染成本、交互记录 | 分页或窗口化，复核键盘焦点、变高行、草稿与滚动恢复 |
| 首屏下载慢 | 构建产物和关键请求链 | 在模块顶层声明 `lazy`，用 Suspense 提供等待界面，补上分包失败后的恢复路径 |

🟢 [nit] 使用 React Compiler 的项目先核实该文件是否参与编译。`useMemo` 和 `useCallback` 是性能工具，业务正确性应允许缓存失效。

```tsx
import { useDeferredValue, useState } from 'react'

function SearchBox() {
  const [query, setQuery] = useState('')
  const deferred = useDeferredValue(query)
  return (
    <>
      <label>搜索 <input value={query} onChange={e => setQuery(e.target.value)} /></label>
      <p aria-busy={query !== deferred}>当前结果对应 {deferred}</p>
    </>
  )
}
```

- 受控输入的值要同步更新。慢列表可消费延迟值并配合稳定的渲染边界。`useDeferredValue` 没有固定延时，也不保证减少网络请求次数。
- `startTransition` 立即调用传入函数。它标记非紧急状态更新，耗时的同步计算仍占用主线程。按测量结果考虑分片或 Worker。
- 多次异步操作完成顺序可能不同。`await` 之后要作为 Transition 的更新，核对是否又用 `startTransition` 包裹。

## 6. React 19 版本差异

| 能力 | 检查条件 |
| --- | --- |
| ref 作为 prop | 19 的函数组件可以直接接收 ref。兼容 React 18 的库仍可保留 `forwardRef`。核实 ref 最终指向的 DOM 或公开句柄。 |
| ref 回调清理 | 19 支持返回清理函数。`ref={node => map.set(id, node)}` 会意外返回 Map，改用块体并在清理时移除记录。 |
| Context | 19 可写 `<ThemeContext value={theme}>`，旧 Provider 仍可用。检查提供方范围及默认值。 |
| `useEffectEvent` | React 19.2 起可用。适合 Effect 内读取最新值又无需重新订阅的逻辑。需要重新连接的依赖仍要保留。该 API 不保证只运行一次。 |
| 资源提示 | `preload`、`preinit` 等可能改变资源竞争顺序。核对请求是否重复、关键资源是否真正提前。 |

## 7. 表单与 Actions

🟡 [important] `useFormStatus` 读取父级 form 的提交状态。把读取逻辑放在 form 内部的子组件中。`useActionState` 的回调先接收上次状态，再接收表单数据。

```tsx
import { useActionState, useState } from 'react'
import { useFormStatus } from 'react-dom'

function Submit() {
  const { pending } = useFormStatus()
  return <button disabled={pending}>{pending ? '保存中' : '保存'}</button>
}

function NameForm({ save }: { save(name: string): Promise<void> }) {
  const [name, setName] = useState('')
  const [status, action] = useActionState(async (_: string, data: FormData) => {
    const value = data.get('name')
    if (typeof value !== 'string' || !value.trim()) return '请填写姓名'
    try {
      await save(value.trim())
      return '已保存'
    } catch {
      return '保存失败，请重试'
    }
  }, '')

  return (
    <form action={action}>
      <label>姓名
        <input name="name" required value={name} onChange={e => setName(e.target.value)} />
      </label>
      <Submit />
      <p role="status">{status}</p>
    </form>
  )
}
```

**验证** · 让保存请求失败，输入框应保留原值供用户重试。示例使用受控输入，因为 Action 正常返回错误文案也可能触发非受控字段重置。

- 模拟快速双击、回车、失败和重试。重要写入要结合服务端幂等与授权验证。禁用按钮只能约束当前界面的交互。
- `useOptimistic` 用于 Action 执行期间的临时展示。检查成功后基础数据是否更新、失败后是否回退，以及重叠操作的最终状态。

## 8. 服务端与错误边界

- 🔴 [must-fix] 对受保护的 Server Function，核实服务端对当前用户、目标资源和参数执行了校验。客户端隐藏按钮无法保证权限。传给客户端的 props 只包含界面需要的字段。
- 🟡 [important] 在支持 Server Components 的框架中，沿模块导入链找 `'use client'` 边界。客户端组件可能参与服务端预渲染，初次渲染直接读 `window` 或存储仍可能失败。
- 🟡 [important] 核对服务端与首次客户端输出的时间、随机数、语言和 DOM 嵌套。表单 ID 可用 `useId`。`onRecoverableError` 用于报告恢复事件，仍应修复产生差异的输入。
- **错误边界** · 覆盖子树渲染异常。普通事件处理器和独立异步回调中的错误需另行处理。检查等待、局部失败、重试和整页恢复。读取本地存储时考虑不可用及内容损坏。
- **内容与数据** · 普通 JSX 文本会被转义。富文本、外部链接、客户端环境变量与日志按[通用清单](frontend-checklist.md)核对。

## 9. 测试与复核

用 Testing Library 等现有工具按标签或角色操作，断言用户可观察的结果。等待异步界面变化，定位 `act` 警告对应的未完成任务。Mock 网络或计时器时保留待测组件的状态逻辑。

- [ ] 插入、重排和切换记录后，草稿与焦点符合产品约定。
- [ ] 条件分支切换时 Hook 顺序合法，重复挂载后订阅数量正确。
- [ ] 快速切换请求时，旧响应、旧错误和旧清理逻辑不会影响当前记录。
- [ ] 表单等待、失败、重试、回退和成功提示可验证。
- [ ] SSR 与客户端的首屏一致，浏览器专属 API 访问时机正确。
- [ ] 性能意见包含可复现交互、测量结果和验证方法。

**意见示例** · 🟡 [important] `OrderList.tsx:36` 将下标作为编辑器的 key。编辑第二行后在首行插入记录，当前草稿会显示在另一个订单下。建议用订单 ID 作 key，并覆盖插入后继续编辑的场景。

## 官方资料

[Hooks 规则](https://react.dev/reference/rules/rules-of-hooks) · [use](https://react.dev/reference/react/use) · [状态重置](https://react.dev/learn/preserving-and-resetting-state) · [Effect 的适用场景](https://react.dev/learn/you-might-not-need-an-effect) · [useEffectEvent](https://react.dev/reference/react/useEffectEvent) · [表单](https://react.dev/reference/react-dom/components/form) · [React 19 升级指南](https://react.dev/blog/2024/04/25/react-19-upgrade-guide)
