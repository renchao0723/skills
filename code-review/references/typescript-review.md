# TypeScript 审查指南

审查 TS 代码时按主题逐项核对。严重度标签：🔴 [must-fix] 阻塞合并；🟡 [important] 应当修复；🟢 [nit] 可选优化。

## 目录

1. 类型系统基础
2. 泛型
3. 高级类型（条件类型 / 映射 / 模板字面量 / 工具类型）
4. 不可变性（immutability）
5. strict 模式与类型断言
6. async/await 与 Promise 模式
7. 类型设计与 API 边界
8. TS 4.9+ / 5.x 新特性
9. 模块与编译配置
10. 类与面向对象
11. 常见审查资源

## 1. 类型系统基础

- 🟡 [important] `any` 滥用（一个函数超过 3 处 any 即超标）；用 `unknown` 代替 `any` 作为输入边界
- 🟡 [important] 对 `unknown` 未做类型收窄（typeof / instanceof / 自定义类型守卫）就直接访问属性
- 🟡 [important] 函数返回类型靠推断但实现变更会静默改变公共 API 签名；导出函数显式标注返回类型
- 🟢 [nit] 用 `object` 代替具体接口，或用 `{}` 作为宽泛类型（`{}` 实际匹配几乎所有非 null 值）
- 🟡 [important] 枚举与联合类型选型不当：字符串常量集合优先字面量联合（`'a' | 'b'`）而非 `enum`（tree-shaking 更友好、无运行时对象）；const enum 跨模块使用有坑
- 🟢 [nit] 可选链与 `&&` 混用的冗余判断（`a?.b && a?.b.c` → `a?.b?.c`）
- 🟡 [important] 类型收窄后的分支里类型又被拓宽（声明 `let x: string | number` 后反复赋值）
- 🟡 [important] 字面量类型被拓宽：`let x = 'a'` 推断为 `string` 而非 `'a'`；需要字面量类型用 `as const` 或显式标注
- 🟢 [nit] 结构化类型（structural typing）误用：两个形状相同但语义不同的类型互相赋值（如 `UserId` 与 `OrderId` 都是 string）——用 branded type 或模板字面量前缀区分
- 🟡 [important] 函数参数双向协变（bivariance）：`strictFunctionTypes` 关闭时方法参数仍双变；回调参数类型可能不安全
- 🟢 [nit] `never` / `void` / `undefined` 选型混乱：不可能的分支用 never、无返回值用 void、可空用 undefined
- 🟡 [important] 接口与类型别名混用无规则：对象形状优先 interface（可扩展、报错友好），联合/元组/工具类型必须 type；团队统一风格

## 2. 泛型

- 🟡 [important] 泛型参数未被使用或只用在一处（无约束价值）；泛型应至少连接两个类型位点（入参与返回值）
- 🟡 [important] 该用泛型时用了具体类型导致函数不通用；或该用具体类型时滥用泛型（过度抽象）
- 🟡 [important] 泛型约束过松或过紧：该加 `extends` 约束未加（内部访问属性报错），或不必要的约束（调用方被迫包装）
- 🟢 [nit] 手写条件类型可实现 `ReturnType<T>` / `Parameters<T>` / `Awaited<T>` 等内置工具类型的效果
- 🟢 [nit] 泛型默认类型未利用（`<T = DefaultT>`），调用方重复传相同类型
- 🟡 [important] 泛型函数中 `T` 被 `as any` / `as unknown as T` 断言绕过（类型安全形同虚设）
- 🟡 [important] 泛型接口/类中未用多态 `this` 类型：返回 `this` 而非具体类名，子类链式调用才不丢类型
- 🟢 [nit] `JSON.parse` 返回的 any 直接当泛型 T 用（数据未验证）；应先校验再断言
- 🟡 [important] 泛型约束中 `keyof T` 与 `T[K]` 未配合（约束了 K extends keyof T 却不用 T[K] 取值类型）
- 🟢 [nit] 泛型变体注解（`in`/`out`，TS 4.7）在库代码中未标注，导致联合/交叉类型组合时类型不兼容
- 🟡 [important] 泛型默认值依赖其他类型参数时的顺序错误（默认类型只能引用前面的参数）

## 3. 高级类型（条件类型 / 映射 / 模板字面量 / 工具类型）

### 条件类型

- 🟡 [important] 条件类型中未用 `infer` 提取类型而是手工断言（应 `T extends Promise<infer U> ? U : T`）
- 🟡 [important] 分配律理解错误：`T extends U ? X : Y` 中 T 为联合时按成员分配，需要整体判断时用 `[T] extends [U]`
- 🟢 [nit] infer 位置错误：`T extends () => infer R ? R : never` 中 R 推断的是返回值；理解 infer 出现在哪一侧
- 🟡 [important] 嵌套条件类型未拆命名中间类型，可读性极差；五层以上嵌套必须拆分

### 映射类型

- 🟢 [nit] 重复的映射类型手写（应利用 `Partial` / `Required` / `Readonly` / `Pick` / `Omit` / `Record` 组合）
- 🟡 [important] 映射类型 `as` 子句重映射 key 未用（如把事件名批量加上 `on` 前缀）
- 🟢 [nit] `keyof` 与映射配合的场景（`{ [K in keyof T]: T[K] }`）与索引签名 `[key: string]: T` 混淆
- 🟡 [important] 需要精确控制修饰符（`-?` 去可选、`-readonly` 去只读）时手工遍历而不用修饰符语法

### 模板字面量类型

- 🟢 [nit] 模板字面量类型未利用（如 `${'get' | 'set'}${string}` 或事件名 `on${Capitalize<K>}`）
- 🟡 [important] 字符字面量操作类型未用：`Uppercase` / `Lowercase` / `Capitalize` / `Uncapitalize` 内建类型可用时手写
- 🟢 [nit] 联合展开膨胀：`${A}${B}` 中 A、B 都是联合时结果组合爆炸，注意类型实例数

### 工具类型与键类型

- 🟢 [nit] 内置工具类型（`ReturnType` / `Parameters` / `InstanceType` / `NonNullable` / `ThisParameterType` / `OmitThisParameter`）可用时手写
- 🟡 [important] `keyof` 结果是 string | number | symbol 联合，遍历时需要 `Extract<keyof T, string>` 收窄
- 🟢 [nit] `Record<string, T>` 与 `{ [k: string]: T }` 等价但更语义化
- 🟡 [important] 索引访问 `T[K]` 与 `keyof T` 的边界：K 为 never 时 `T[never]` 是 never，K 越界时编译报错
- 🟢 [nit] 函数重载场景未用 `ThisParameterType` / `OmitThisParameter` / `Parameters` 精确提取

## 4. 不可变性（immutability）

- 🟡 [important] 应只读的数据未标 `Readonly<T>`（配置项、DTO、常量表）；防止内部误改
- 🟡 [important] 函数参数中的对象/数组未被修改却未标 readonly（`readonly T[]` vs `T[]`）
- 🔴 [must-fix] `Object.freeze` 只冻结顶层而内层仍可变（浅冻结）却当作深冻结使用；需深冻结或嵌套 Readonly
- 🟡 [important] readonly 数组参数实际接受可变数组，函数内部 `push`/`sort` 修改入参（副作用改调用方数据）；先拷贝再改
- 🟢 [nit] `as const` 未利用：整棵树 readonly + 字面量类型一步到位
- 🟢 [nit] 递归只读（`DeepReadonly`）手写递归映射类型
- 🟡 [important] 数组方法误用改变原数组：`sort` / `reverse` / `splice` / `push` 直接改原数组（改用 `toSorted` / `toReversed` / `toSpliced`（ES2023）或先拷贝）
- 🟡 [important] 状态管理中的状态对象未冻结/未拷贝，共享引用被多处修改（Vuex/Pinia/Redux 场景中常见）
- 🟢 [nit] Map/Set 的键值对集合类型未用 `ReadonlyMap` / `ReadonlySet` 表达只读意图
- 🟢 [nit] 函数嵌套对象参数的内部字段未标 readonly（浅 readonly 只保护第一层）

## 5. strict 模式与类型断言

- 🔴 [must-fix] tsconfig 未开 `strict`（或关键子项 `strictNullChecks` 被单独关闭）
- 🔴 [must-fix] `noImplicitAny` 关闭后放任隐式 any 遍布（开启 strict 的核心目的之一）
- 🟡 [important] 非空断言 `!` 链式使用（`a!.b!.c`）或用在运行时可能为空的值上
- 🟡 [important] `@ts-ignore` / `@ts-expect-error` / `eslint-disable` 无注释原因；`@ts-ignore` 应优先换成 `@ts-expect-error`（错误消失时报错提醒）
- 🟡 [important] 用 `as` 断言掩盖类型不匹配（`value as SomeType` 强转）；应通过类型守卫或重构对齐
- 🟢 [nit] `as const` 可替代的手写字面量类型标注
- 🟡 [important] `strictFunctionTypes` 下仍用双断言 `as unknown as T` 绕过类型系统（应审视设计）
- 🟡 [important] `noUncheckedIndexedAccess` 场景下仍用 `arr[0]` 直接当非空使用（应判断 undefined 或用 `at()`）

## 6. async/await 与 Promise 模式

- 🔴 [must-fix] await 的 Promise 未捕获错误且无上游 catch（未处理 rejection 使进程/页面崩溃）
- 🟡 [important] 串行 await 本可并行的异步操作（`await a(); await b();` 互不依赖 → `Promise.all`）
- 🟡 [important] `forEach` 中 async 回调（回调不被 await，错误与完成时机失控）；改用 `for...of` + await 或 `Promise.all(map)`
- 🟡 [important] async 函数命名与返回不一致；`Promise<void>` 显式声明
- 🟢 [nit] async 函数 try/catch 包裹整个函数体导致成功路径也被捕获；缩窄 try 范围到 await 处
- 🟡 [important] 竞态：多个异步写同一状态未处理先后顺序（如搜索请求未取消旧请求）；用 AbortController / 序号标记
- 🟢 [nit] `.then` 里再嵌套 `.then`（改用 async/await 扁平化）
- 🟢 [nit] 链式调用缺 `.finally`，loading 状态忘记复位
- 🟡 [important] `Promise.all` fail-fast 特性被忽略：业务需全部完成时用 `allSettled`
- 🟢 [nit] 顶层 await（top-level await）在模块作用域直接阻塞（ESM 支持，CJS 不支持）；注意模块加载顺序副作用
- 🟢 [nit] `Promise.withResolvers`（ES2024）可替代手写 `new Promise + 暴露 res/rej` 模式

## 7. 类型设计与 API 边界

- 🟡 [important] 导出类型与运行时值混在同一个 export；用 `export type` 明确区分
- 🟢 [nit] 公共 API 参数用 `any`/宽泛类型，调用方失去类型提示
- 🟡 [important] 重复定义与后端 DTO 不一致的类型（字段名 drift）；生成类型或单一来源
- 🟢 [nit] 判别联合（discriminated union）未用尽性检查（`default` 分支的 `never` 检查）
- 🟡 [important] 类型守卫函数（`isXxx`）实现与签名不符（守卫内不检查关键判别字段）
- 🟡 [important] 复杂对象字面量直接传参触发 excess property check 被绕过（先赋变量再传）；注意 excess property checking 只作用于字面量
- 🟢 [nit] 品牌类型（branded/nominal type）未利用：`type UserId = string & { readonly __brand: 'user' }`
- 🟢 [nit] `satisfies` 操作符（TS 4.9）未用：既校验又保留推断（配置对象、联合匹配）

## 8. TS 4.9+ / 5.x 新特性

- 🟢 [nit] 未利用 `satisfies`（4.9）：配置对象既想类型校验又保留字面量推断时首选
- 🟡 [important] ES 装饰器（TS 5.0）：标准 ES 装饰器与旧 `experimentalDecorators` 语义不同，混用会出问题；新代码用标准语法
- 🟢 [nit] `const` 类型参数（TS 5.0）：需要保留字面量推断的泛型调用 `<const T>` 场景（元组、对象字面量）
- 🟢 [nit] `accessor` 关键字（TS 5.0）自动生成 getter/setter，但默认 public 可变；注意访问性控制
- 🟢 [nit] `using` 声明与 `await using`（TS 5.2）：资源需确定性释放时优先于 try/finally
- 🟢 [nit] `import type` 与普通 import 混用无规则；`verbatimModuleSyntax` 开启后混用会报错（类型导入统一用 `import type`）
- 🟢 [nit] `export type *`（TS 5.0）与 `import type * as NS` 未用
- 🟢 [nit] 枚举增强（TS 5.0）：`enum` 支持所有字符串/数字成员；但优先仍推荐字面量联合
- 🟡 [important] `--moduleResolution bundler` 与 `module: esnext` 搭配才生效；混用 node16 会报错

## 9. 模块与编译配置

- 🟡 [important] tsconfig 目标与运行环境不一致：`target` 低于运行环境（无谓降级）；或 `module` 与打包器不匹配
- 🟡 [important] `moduleResolution` 与 `module` 不匹配导致打包器解析差异（bundler/node16/nodenext）
- 🟢 [nit] `paths` 别名与打包器 alias 不一致，生产环境解析失败
- 🟡 [important] `skipLibCheck` 关闭导致构建变慢且报第三方库内部类型错误；一般开启
- 🟢 [nit] `noUncheckedIndexedAccess` 未开：`arr[0]` 返回 `T | undefined`，更安全但注意与泛型索引的交互
- 🟡 [important] `isolatedModules`/`verbatimModuleSyntax` 下用跨文件 `const enum`：单文件转译器无法内联
- 🟢 [nit] `exactOptionalPropertyTypes` 未评估开启：区分"缺失"与"显式 undefined"，API 边界严格化
- 🟡 [important] `useDefineForClassFields` 与目标版本交互：`target: ES2022+` 默认 true，类字段用 `define` 语义可能覆盖父类 getter/setter；迁移自旧代码库时注意行为差异

## 10. 类与面向对象

- 🟡 [important] 构造函数参数属性（`constructor(private x: T)`）与类体字段混用无规则（团队统一）
- 🟡 [important] `DOM` 类型断言滥用（`document.getElementById('x') as HTMLInputElement`）；用泛型 `getElementById<...>` 或 null 检查
- 🟡 [important] 类字段初始化顺序依赖：字段初始化器引用了构造函数参数属性（严格模式下 `useDefineForClassFields` 可能 undefined）
- 🟢 [nit] 接口合并声明（declaration merging）被滥用（全局类型污染）
- 🟢 [nit] `override` 关键字（TS 4.3+）未用：重写父类方法缺标记，父类改名后子类静默脱钩
- 🟡 [important] 抽象类与接口选型混乱：仅定义契约用 interface；需共享实现才用 abstract class

## 10. 常见审查资源

- TypeScript Handbook（类型收窄、泛型、条件类型章节）
- TypeScript Release Notes（4.9 satisfies、5.0 decorators/const type params、5.2 using）
- `tsconfig` 各项含义：TypeScript Docs - TSConfig Reference
