# React 19 审查指南

审查 React 代码时按主题逐项核对。严重度标签：🔴 [must-fix] 阻塞合并；🟡 [important] 应当修复；🟢 [nit] 可选优化。

## 目录

1. 组件设计与渲染
2. JSX 与渲染逻辑
3. Hooks 规则与依赖
4. 状态管理与数据获取
5. 性能优化
6. React 19 新特性
7. 表单与并发特性
8. 安全与边界
9. 工程化与测试
10. 常见审查资源

## 1. 组件设计与渲染

- 🟡 [important] 单组件 > 300 行或 JSX 嵌套 > 4 层未拆分
- 🟡 [important] 组件内定义子组件（render 中创建新组件类型 → 每次渲染卸载重挂、状态丢失）；提到外部或用 children
- 🟢 [nit] props drilling 超过 3 层未用 Context / 组合组件
- 🟢 [nit] 布尔 prop 命名含 is/has 前缀风格不统一（团队约定）
- 🟡 [important] 列表渲染 key 用数组索引且列表会增删排序 → 状态错位；用稳定业务 id
- 🟢 [nit] 组件命名未用 PascalCase（`const myButton = () => ...` 不被当作组件渲染）
- 🟡 [important] 隐式返回 `undefined` 造成空渲染无 fallback（条件渲染 `cond && <A/>` 中 cond 为 0 时渲染 0）
- 🟢 [nit] 默认导出组件无法被编辑器快速重命名（团队可约定具名导出）
- 🟢 [nit] 组件 props 未集中定义或散落 JSX 中难读（考虑解构 props 提升可读性）

## 2. JSX 与渲染逻辑

- 🟡 [important] JSX 中内联复杂表达式（多层三元、IIFE）；提为变量或子组件
- 🟢 [nit] 未用 Fragment 简写 `<>...</>` 或多层 Fragment 无 key 需求却用完整标签
- 🟢 [nit] 布尔 prop 传值 `enabled={true}` 冗余（`enabled` 即可）
- 🟢 [nit] 事件处理器内联匿名函数导致每次渲染重建（仅性能敏感场景需 useCallback）
- 🟡 [important] 条件渲染用 `&&` 且左侧可能为数字 0 / NaN（会渲染出来）；用 `Boolean(x) &&` 或显式三元
- 🟢 [nit] dangerouslySetInnerHTML 以外的字符串拼接 HTML（等效 XSS 风险）；一律不用

## 3. Hooks 规则与依赖

- 🔴 [must-fix] 在条件 / 循环 / 嵌套函数中调用 Hook，违反 Hook 规则
- 🟡 [important] `useEffect` 依赖数组故意漏依赖（会导致 stale closure 读取旧值）；重新设计让依赖完整
- 🟡 [important] effect 内未清理（定时器 / 订阅 / 事件监听）；必须返回 cleanup
- 🟢 [nit] effect 只在挂载时执行一次却依赖了会变的值（应拆分：一次性逻辑用空依赖，响应式逻辑用完整依赖）
- 🟢 [nit] 可用 `useDeferredValue` / `useTransition` 替代手写 debounce 的场景
- 🟡 [important] 用 effect 派生状态（`useEffect` 里 setState 同步 props 到 state）；应直接在渲染时计算或用 key 重置
- 🟡 [important] 依赖数组中传对象/数组字面量导致每次都触发（应传稳定引用或原始值）
- 🟢 [nit] 自定义 Hook 未以 `use` 开头命名（lint 可查出，但评审也应关注）
- 🟡 [important] useEffect 中执行了本该在事件处理器中执行的逻辑（如提交请求）；事件逻辑不进 effect
- 🟢 [nit] `useLayoutEffect` 滥用于非布局测量场景（阻塞渲染，一般用 useEffect）

## 4. 状态管理与数据获取

- 🔴 [must-fix] 直接修改 state（`arr.push` 后 `setState(arr)`）；必须不可变更新
- 🟡 [important] effect 中无取消机制的数据获取（组件卸载后 setState、快速切换时的竞态）；用 `ignore` 标记 / AbortController
- 🟡 [important] 派生状态存进 state 再手动同步（`useEffect` 里 setState 同步）；应直接 computed 渲染
- 🟡 [important] 多个 state 总是一起变化未合并为一个对象或 reducer
- 🟢 [nit] 简单共享状态用了重型库（团队约定内评估 Context 是否足够）
- 🟡 [important] setState 后立即读取 state 期望拿到新值（异步批处理）；用临时变量或函数式更新
- 🟢 [nit] 函数式更新中未用 prev 而依赖外部闭包值（`setState(prev => prev + 1)` 才安全）
- 🟡 [important] Context value 未拆分导致无关消费者全量重渲染（拆 context 或 memo value）
- 🟢 [nit] URL 状态（筛选/分页）未同步到 searchParams（刷新丢失）
- 🟡 [important] 竞态：快速切换筛选条件时旧请求结果覆盖新结果；AbortController / ignore 标记

## 5. 性能优化

- 🟡 [important] 向 memo 化子组件传递内联对象/函数/数组字面量导致 memo 失效；用 `useMemo`/`useCallback` 或提取常量
- 🟢 [nit] 无测量依据的盲目 useMemo/useCallback（过度优化反而增加开销）
- 🟡 [important] 大列表无虚拟化（> 1000 条）
- 🟡 [important] 首屏同步 import 重型库（编辑器 / 图表）；用 `lazy` + Suspense
- 🟢 [nit] Context value 未 memo 化导致所有消费者重渲染
- 🟢 [nit] 图片未懒加载 / 未压缩；banner 用 WebP/AVIF
- 🟢 [nit] `React.StrictMode` 双调用副作用被误解为 bug（仅开发环境）
- 🟡 [important] 长任务阻塞主线程（同步大数据处理）；用 `useTransition` 标记非紧急更新或分片

## 6. React 19 新特性

- 🟢 [nit] 手写 ref 转发可改用 `ref` 作为常规 prop（19 起 ref 可直接传入函数组件，不再需要 forwardRef）
- 🟢 [nit] 可用 `use()` 读取 Promise / Context 简化条件渲染（在条件中读取、配合 Suspense）
- 🟢 [nit] 手写"只触发一次"的 useEffect 可改用 `useEffectEvent`（实验性，关注版本）
- 🟢 [nit] 表单未用 Actions / `useFormStatus` / `useOptimistic`（表单提交与乐观更新场景）
- 🟡 [important] 服务端组件中使用了仅客户端的 API（useState/effect）却未标 `'use client'` 边界
- 🟡 [important] `useEffect` 依赖数组为空但读取了 props/state（lint 会报，非故意挂载一次逻辑）
- 🟢 [nit] `ref` 回调可返回清理函数（19 起支持），替代手动解绑逻辑
- 🟢 [nit] `<Context>` 可直接作为 Provider（`<ThemeContext value={...}>`），不再需要 `<ThemeContext.Provider>`
- 🟢 [nit] 资源预加载 API（`preload` / `preinit`）未用于关键资源提示
- 🟢 [nit] 水合错误边界未用（`onRecoverableError`，19 起可捕获部分水合失败）

## 7. 表单与并发特性

- 🟡 [important] 表单提交未处理 pending 状态（重复提交）；用 `useFormStatus` / action 的 pending
- 🟡 [important] 表单校验只在客户端做（服务端必须复查）；或校验逻辑前后端不一致
- 🟢 [nit] 未用 `useOptimistic` 做乐观更新（点赞/收藏等场景）
- 🟢 [nit] 受控/非受控混用同一个 input（先非受控后受控报错）
- 🟡 [important] 并发特性下 stale state：`startTransition` 内读取的状态可能是旧快照；在调用前读取

## 8. 安全与边界

- 🔴 [must-fix] `dangerouslySetInnerHTML` 接收用户可控输入 → XSS；必须 DOMPurify 白名单
- 🔴 [must-fix] 秘钥/AK 硬编码在组件或前端 bundle 中
- 🔴 [must-fix] Server Action（`'use server'` 暴露的函数）未做鉴权——客户端可直接调用；每个 action 必须校验会话/权限
- 🟡 [important] Server Action 入参未校验（客户端可伪造任意结构）；用 zod/valibot 校验
- 🟡 [important] Server Component 中把敏感数据序列化传给客户端组件（props 会进 RSC payload 可见）；脱敏后再传
- 🟡 [important] 渲染用户输入到 `href` / `src`（`javascript:` 协议注入）；白名单校验协议
- 🟡 [important] 错误边界缺失：路由级 / widget 级无 ErrorBoundary，一处崩溃白屏
- 🟢 [nit] 列表 key 用索引同时列表项含输入状态（受控输入错位风险）
- 🟡 [important] 用户输入直接作为 style 对象（CSS 注入 `expression()` 旧 IE 场景或 url 注入）
- 🟡 [important] localStorage 读写未 try/catch（隐私模式下抛异常）
- 🟢 [nit] `target="_blank"` 未加 `rel="noopener noreferrer"`（反向标签劫持）

## 9. 工程化与测试

- 🟡 [important] 组件无任何测试（纯逻辑 utils / hooks 至少要有单测）
- 🟡 [important] 测试断言实现细节（state 内部值）而非用户行为（ Testing Library 原则）
- 🟢 [nit] 测试中 `act()` 警告被忽略（副作用更新未被包裹）
- 🟢 [nit] Mock 精度过粗（整个模块被 mock，实际只用到一部分）
- 🟡 [important] 环境变量直接暴露到客户端 bundle（`NEXT_PUBLIC_` / `VITE_` 前缀审查，非公开变量禁入前端）

## 10. 常见审查资源

- React 官方文档 "You Might Not Need an Effect"——评审 effect 滥用的权威依据
- React 19 升级指南——ref as prop / Actions / use() 的迁移参考
- React 官方文档 "Preserving and Resetting State"——key 重置与状态管理策略
- Testing Library 文档——测试断言的最佳实践
