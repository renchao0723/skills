# Vue 3 审查指南

审查 Vue 3 代码时按主题逐项核对。严重度标签：🔴 [must-fix] 阻塞合并；🟡 [important] 应当修复；🟢 [nit] 可选优化。

## 目录

1. 响应性系统（ref / reactive / computed / 响应性丢失）
2. Props 与 Emits
3. Watchers
4. Composables
5. 生命周期与副作用清理
6. 组件通信与注入（provide/inject / 事件）
7. Vue 3 最新特性（3.3 / 3.4 / 3.5）
8. 组件结构与模板
9. 状态管理与性能
10. 路由、国际化与错误处理
11. 常见审查资源

## 1. 响应性系统

### ref 与 reactive 选型

- 🟡 [important] `ref()` 包裹对象后被**整体替换**（`state = {...}`），或被解构丢失响应性——对象整体用 `reactive`、需替换时用 `ref` 并改 `.value`
- 🟡 [important] 解构 `reactive` 对象（`const { count } = reactive(state)`）导致响应性丢失；应使用 `toRefs`/`toRef` 保持响应式
- 🟢 [nit] 对原始值用 `reactive`（警告且无效）——原始值必须用 `ref`
- 🟢 [nit] 频繁整体替换的大对象未考虑 `shallowRef`（避免深层依赖追踪开销）
- 🟢 [nit] 大型只读数据（如常量字典）用 `markRaw` / `shallowReactive` 跳过代理，性能更好

### 响应性丢失场景

- 🟡 [important] 将 reactive 对象传入普通函数后解构/展开使用，响应性在函数内失效
- 🟡 [important] `props` 被解构为本地变量后失去响应性（3.5 之前；3.5+ 响应式 props 解构需编译器支持，见第 7 节）
- 🟢 [nit] 模板中 `{{ obj.items.map(...) }}` 每次渲染重建数组；应提为 computed
- 🟡 [important] 把 ref 放入 reactive 对象后访问时漏掉嵌套层级（reactive 会自动解包顶层 ref，但数组/Map 内的 ref 不会自动解包）

### computed

- 🔴 [must-fix] 在 computed 中执行副作用（异步请求、修改其他状态）——computed 必须纯函数；副作用用 watch
- 🟡 [important] computed 内依赖了未被追踪的值（如外部普通变量），导致缓存永不失效或计算过期
- 🟢 [nit] 可用 computed 替代的 watch + 手动赋值模式（`watch(a, () => b = f(a))` → `const b = computed(() => f(a))`）
- 🟢 [nit] 可写 computed（`get`/`set`）可实现 v-model 双向计算属性，避免 watch+state 冗余
- 🟡 [important] computed 返回新对象/数组导致依赖它的 watch/渲染误触发（引用变化）；必要时用 shallow 比较或稳定引用

## 2. Props 与 Emits

### 定义与校验

- 🟡 [important] `defineProps` 无类型约束（TS 项目中应 `defineProps<{ items: Item[] }>()`）
- 🟡 [important] 对象/数组 prop 未显式标注可选性与默认值（`withDefaults`），运行时 undefined 穿透
- 🟡 [important] `defineEmits` 未声明事件签名，`emit('change', payload)` 类型不受约束
- 🔴 [must-fix] 直接修改 props（`props.list.push(x)` / `props.title = 'x'`）——单向数据流红线；通过 emit 通知父组件，或用 `defineModel`（3.4+）
- 🟢 [nit] 运行时 props 校验（`validator`）与 TS 类型重复声明（TS 项目中可省）
- 🟡 [important] 嵌套对象 prop 的深层变更未触发父级更新预期（对象引用不变时），却依赖它触发渲染

### 双向绑定与透传

- 🟢 [nit] 手写 `modelValue` prop + `update:modelValue` emit 冗长（3.4+ 应用 `defineModel()`）
- 🟡 [important] `v-model` 参数名与 emit 名不一致（`v-model:title` 应配 `update:title`）
- 🟢 [nit] prop 透传未用 `useAttrs` / `v-bind="$attrs"` 显式处理，属性意外落到根元素
- 🟢 [nit] 多根组件（fragment）未指定 `inheritAttrs: false` + 手动绑定 `$attrs`，属性无法落到 DOM
- 🟡 [important] 未用 `defineExpose` 显式暴露，父组件通过模板 ref 访问了子组件内部所有状态

## 3. Watchers

- 🔴 [must-fix] watch 回调中修改被监听源本身且无终止条件 → 无限循环
- 🟡 [important] `deep: true` 监听大对象（成本高）；优先监听具体 getter（`() => state.a.b`）
- 🟡 [important] watch source 写成对象属性访问（`watch(state.count, ...)`）——响应性未建立，应用 getter `() => state.count`
- 🟡 [important] 异步 watch 回调未处理竞态（快速连续触发时旧结果覆盖新结果）；用 `onCleanup` 取消过期请求
- 🟢 [nit] 需要立即执行却用 `watch` + 手动调用（应用 `immediate: true` 或 `watchEffect`）
- 🟢 [nit] `watch` 与 `watchEffect` 选型混乱：依赖明确用 watch（可拿到新旧值），依赖多且只需副作用用 watchEffect
- 🟡 [important] 在组件 setup 之外创建 watch 未手动停止（组件外 watch 不自动绑定生命周期，长期运行泄漏）
- 🟢 [nit] `watchPostEffect` / `watchSyncEffect` 未按场景选择（需要访问更新后 DOM 时用 post）
- 🟡 [important] 监听 reactive 数组时用 `deep` 而不是监听数组本身的引用变化（`push` 不触发 watch 数组引用，需 deep 或 getter）
- 🟢 [nit] `once: true`（3.4+）可替代手动 stop 的一次性 watch

## 4. Composables

- 🟡 [important] composable 内创建的 watch / 事件监听 / 定时器未在 `onUnmounted` 清理 → 内存泄漏
- 🟡 [important] composable 接收 ref 参数时直接 `.value` 取值一次（丢失响应链）；应保持 ref 透传或在 computed/watch 内访问
- 🟡 [important] 参数可能为 ref 也可能为原始值时未用 `toValue`（3.3+）统一处理
- 🟡 [important] 全局单例状态用模块级 `ref` 但无命名空间隔离，多实例共用相互污染；必要时用 `provide/inject` 或工厂函数
- 🟢 [nit] composable 返回普通对象而非 ref/computed（解构后失去响应性）；或返回值未用 readonly 保护
- 🟢 [nit] composable 命名不以 `use` 开头（约定）
- 🟢 [nit] 一段逻辑在 ≥2 个组件重复出现，未抽取 composable
- 🟡 [important] composable 内直接修改传入的 reactive 状态（副作用越界）；应通过返回值/回调通信
- 🟢 [nit] 副作用型 composable 未返回清理函数（无法被调用方在非组件环境手动停止）

## 5. 生命周期与副作用清理

- 🟡 [important] 定时器 / 事件监听 / WebSocket 在 `onUnmounted` 未清理
- 🟡 [important] 在 `onMounted` 之前访问 DOM ref（应为 null 检查）；SSR 环境中在 setup 直接访问 window/document
- 🟢 [nit] `onBeforeUnmount`（清理）与 `onUnmounted`（统计上报）选择不当
- 🟢 [nit] SSR 不兼容的 API 未用 `import.meta.env.SSR` / `onMounted` 保护（如 window 监听）
- 🟡 [important] keep-alive 组件用 `onUnmounted` 做清理（应配 `onDeactivated`/`onActivated`，卸载时机不同）

## 6. 组件通信与注入

- 🟡 [important] `provide/inject` 无 `InjectionKey` 类型（TS 项目中应 `inject<Type>(key)`，key 用 `Symbol` + `InjectionKey<T>`）
- 🟢 [nit] provide 的响应式对象未用 `readonly()` 包裹，子组件可随意改全局状态
- 🟡 [important] 跨层级通信滥用事件总线（Vue 3 已移除 $on，用 mitt 等库时未类型约束、未清理监听）
- 🟢 [nit] 插槽未用作用域插槽传递数据，而是通过 props 反向传（设计别扭）
- 🟢 [nit] 具名插槽 `#name` 写法与旧 `slot="name"` 混用（后者已废弃）

## 7. Vue 3 最新特性（3.3 / 3.4 / 3.5）

### 3.3

- 🟢 [nit] `defineModel` 前身：`defineProps` 解构稳定性（3.3 起稳定）
- 🟢 [nit] `toValue` 未用于统一 ref/getter/原始值参数

### 3.4

- 🟢 [nit] 手写 `v-model` 的 prop+emit 组合可改用 `defineModel()`（代码更短且类型自动推导）
- 🟢 [nit] `watch` 的 `once: true` 一次性监听未用
- 🟢 [nit] `v-memo` 可优化但未用（长列表中依赖不变的节点跳过更新）

### 3.5

- 🟢 [nit] 未评估 `<script setup>` 中 `defineProps` 响应式解构：解构的 prop 在模板中保持响应性，且可配默认值——仍需注意传给组合式函数时的响应性
- 🟢 [nit] 未用 `useTemplateRef()` 代替 `ref(null)` + 同名字符串 ref 的旧写法（3.5 前两者必须同名）
- 🟢 [nit] `onWatcherCleanup` 未用（3.5+）：在 watch 回调中异步清理替代 onCleanup 参数
- 🟢 [nit] `Lazy Hydration`（3.5 懒水合）未用于 SSR 低优先级组件

### 废弃与迁移

- 🟡 [important] 使用已废弃 API：`Vue.set` / `Vue.delete` / 事件总线 `$on`/`$off` / filters / `$listeners`（Vue 2 遗留）
- 🟡 [important] Vue 2 → 3 迁移残留：`beforeDestroy`/`destroyed`（应为 `onBeforeUnmount`/`onUnmounted`）
- 🟡 [important] Suspense / Teleport 内的异步组件未处理加载与错误态（`#fallback` / `onErrorCaptured`）

## 8. 组件结构与模板

- 🟡 [important] 单组件 > 500 行或模板嵌套 > 5 层，未拆子组件
- 🟡 [important] 模板中复杂逻辑（三元嵌套、方法链）；应提为 computed
- 🔴 [must-fix] `v-html` 接收用户可控输入 → XSS；确需富文本时用 DOMPurify 白名单
- 🟡 [important] v-for 与 v-if 同元素使用（v-if 优先级高于 v-for，性能与语义问题）；用 computed 过滤或 `<template v-if>` 包裹
- 🟢 [nit] v-for 未绑 key 或 key 用索引（列表可变时状态错位）
- 🟢 [nit] Options API 与 `<script setup>` 混用（团队一致性）；未用 `<script setup>` 的组件考虑迁移
- 🟢 [nit] 组件名未用 PascalCase（模板中 `<my-component>` 与 `<MyComponent>` 混用）
- 🟢 [nit] 模板 ref 未在 `onMounted` 后使用（挂载前为 null）
- 🟡 [important] 动态组件 `<component :is>` 未提供 fallback 组件（未知组件名渲染失败）

## 9. 状态管理与性能

- 🟡 [important] 组件库全量引入 `import ElementPlus from 'element-plus'` → bundle 膨胀；按需引入
- 🟡 [important] 全局状态放 Pinia 却在组件内绕过 action 直接改 state（`store.xxx = 1`）；状态变更应收敛到 action
- 🟢 [nit] Pinia store 未区分 setup store 与 option store 风格（团队统一）
- 🟡 [important] 频繁变化的列表无 key 稳定策略 / 无 `v-memo` 优化
- 🟢 [nit] 路由组件未用 `defineAsyncComponent` / 动态 import 懒加载
- 🟡 [important] 大数据渲染无虚拟滚动（> 1000 条）
- 🟢 [nit] `v-once` 未用于纯静态节点（跳过后续更新）

## 10. 路由、国际化与错误处理

- 🟡 [important] 路由守卫中异步校验（鉴权/权限）未处理 pending 态；`beforeEach` 忘记 `next()` 或遗漏分支
- 🟡 [important] 路由懒加载 `component: () => import(...)` 未配 loading/error 处理（加载失败白屏）
- 🟡 [important] 动态路由参数变化（同一路由 `/user/1` → `/user/2`）组件复用，依赖 params 的数据未用 `watch(route.params)` 重新拉取
- 🔴 [must-fix] 路由跳转目标来自用户输入未做白名单（open redirect）；`router.push(untrustedUrl)` 校验
- 🟡 [important] 硬编码中文/英文字符串未走 vue-i18n（多语言产品）；`$t()` key 命名无模块前缀
- 🟡 [important] `v-html` 用于 i18n 富文本时未确保翻译内容可信（翻译文件被篡改即 XSS）
- 🟡 [important] `app.config.errorHandler` 未配置：组件内错误无统一上报，线上问题无从排查
- 🟡 [important] 异步组件/路由无 loading 与 error 状态（`defineAsyncComponent` 的 `loadingComponent`/`errorComponent` 缺失）
- 🟢 [nit] `onErrorCaptured` 未用于组件树局部错误兜底（如第三方 widget 隔离）

## 11. 常见审查资源

- Vue.js 官方文档：响应式基础 / 深入响应性系统 / 组合式 API 章节
- Vue 3 Release Notes（3.4 defineModel、3.5 响应式 props 解构 / useTemplateRef）
- Vue Router / Pinia 官方文档（状态管理与路由懒加载模式）
