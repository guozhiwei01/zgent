# 🔬 Agent 框架核心对比与生产化路线图

## 对比对象

| # | 项目 | 语言 | 代码量 | Star | 定位 |
|---|------|------|--------|------|------|
| 1 | **my_agent**（你的） | Python | ~400行 | - | 学习框架 |
| 2 | **Nanobot** (HKUDS) | Python | ~4,000行 | 37k+ | 轻量级个人 Agent |
| 3 | **OpenAI Codex CLI** | Rust + TS | ~50,000行 | 79k+ | 终端编码 Agent |
| 4 | **Claude Code** (泄露) | TypeScript | ~512,000行 | - | 生产级编码 Agent |
| 5 | **OpenClaw** | TypeScript | ~100,000行+ | 367k+ | 全平台个人助手 |

---

## 1. 核心循环对比

所有 Agent 的心脏都是同一个模式：**Think → Act → Observe → Loop**

````carousel
### my_agent（你的实现）
```python
for iteration in range(self.max_iterations):       # ← 有限循环
    governed = self.governor.govern(messages)       # ← 治理
    response = await self.provider.chat(governed)   # ← Think
    if not response.should_execute_tools:           # ← Decide
        return response.content
    # Act + Observe: 执行工具，结果追加到 messages
```
**特点**：最简洁，无重试/续写逻辑
<!-- slide -->
### Nanobot（参考实现）
```python
for iteration in range(max_iterations):
    messages = self._fix_orphan_tool_results(messages)
    messages = self._truncate(messages)
    messages = self._snip_history(messages)
    response = await provider.chat(messages, tools)
    if response.finish_reason == "length":          # ← 续写
        continue
    if not response.tool_calls:
        break
    results = await self._execute_tools(response)   # ← 并发执行
```
**特点**：有续写、并发工具执行、精确 token 预算
<!-- slide -->
### Claude Code（泄露源码分析）
```
while(tool_use):
    context = compact_if_needed(messages)        # ← AutoCompact
    response = await claude.chat(context)
    if response.has_tool_calls:
        for tool in response.tool_calls:
            check_permission(tool)               # ← 权限门控
            result = execute_in_sandbox(tool)
            messages.append(result)
    if should_spawn_subagent(response):
        spawn_subagent(task)                     # ← 多 Agent
```
**特点**：权限系统、子 Agent 编排、多层压缩
<!-- slide -->
### OpenAI Codex CLI（Rust 实现）
```
核心在 codex-rs/ 目录（96.2% Rust）
- 沙箱隔离（landlock / seatbelt）
- 流式 API 响应
- 三级权限模式：suggest / auto-edit / full-auto
- 本地运行，不依赖云端
```
**特点**：性能极致、安全沙箱、纯本地执行
<!-- slide -->
### OpenClaw（全平台助手）
```
Gateway → Channel Router → Agent Loop → Tool Executor
  ↑                                           ↓
  └── 20+ Channel (WhatsApp/Telegram/...)  ←──┘
```
**特点**：多渠道接入、多 Agent 路由、语音唤醒、Live Canvas
````

---

## 2. 七维核心对比

### 2.1 Provider 抽象层

| 框架 | 实现方式 | 支持模型数 |
|------|---------|-----------|
| **my_agent** | `LLMProvider` 基类 + `DashScopeProvider` | 1（通义千问） |
| **Nanobot** | `Provider` 基类 + OpenAI 兼容协议 | 10+（OpenAI/Claude/DeepSeek/vLLM） |
| **Codex CLI** | Rust trait + OpenAI Responses API | 仅 OpenAI 系列 |
| **Claude Code** | 硬绑定 Anthropic API | 仅 Claude 系列 |
| **OpenClaw** | 多 Provider + Model Failover + 自动轮转 | 20+（所有主流模型） |

> **你的差距**：只支持 1 个 Provider，无 Failover（调用失败直接崩）

### 2.2 工具系统

| 框架 | 注册方式 | 工具数 | 并发 | 沙箱 |
|------|---------|--------|------|------|
| **my_agent** | `ToolRegistry.register()` | 2（shell/file） | ❌ 串行 | ❌ 无 |
| **Nanobot** | 自动扫描 + MCP 协议 | 10+ | ✅ read_only 并发 | ✅ bwrap |
| **Codex CLI** | 内置 + `.codex/skills/` | 5+ | ✅ | ✅ landlock/seatbelt |
| **Claude Code** | 内置 + 权限门控 | 15+ | ✅ | ✅ 完整沙箱 |
| **OpenClaw** | 内置 + Skills + MCP | 30+ | ✅ | ✅ Docker/SSH |

> **你的差距**：无并发、无沙箱、无 MCP 支持

### 2.3 上下文治理（Governance）

| 框架 | Token 估算 | 压缩策略 | 裁剪策略 |
|------|-----------|---------|---------|
| **my_agent** | `len(content)` 字符数 | 硬截断 30K | 保留首尾 10 条 |
| **Nanobot** | `estimate_prompt_tokens_chain()` | MicroCompact（本地编辑） | 按 token 预算动态保留 |
| **Codex CLI** | tiktoken 精确计算 | 流式增量压缩 | 滑动窗口 |
| **Claude Code** | 精确 token 计算 | MicroCompact + AutoCompact（LLM 摘要） | 多层：本地 → LLM 摘要 → 裁剪 |
| **OpenClaw** | 模型相关 tokenizer | 多策略压缩 | 动态窗口 + 关键消息钉住 |

> **你的差距**：估算粗糙、无摘要压缩、裁剪策略过于简单

### 2.4 记忆与持久化

| 框架 | 短期记忆 | 长期记忆 | 跨会话 |
|------|---------|---------|--------|
| **my_agent** | JSONL 历史 | ❌ 无 | ✅ Session 文件 |
| **Nanobot** | JSONL 历史 | MEMORY.md + SOUL.md + Dream 整合 | ✅ 多会话 |
| **Codex CLI** | 内存 + 文件 | `.codex/` 配置目录 | ❌ 无（无状态） |
| **Claude Code** | 内存上下文 | `CLAUDE.md` 项目记忆 | 部分 |
| **OpenClaw** | Session 历史 | 多级记忆 + 文件持久化 | ✅ 多会话多 Agent |

> **你的差距**：无长期记忆提取、无 Dream 整合机制

### 2.5 多 Channel / MessageBus

| 框架 | 架构 | 支持渠道 |
|------|------|---------|
| **my_agent** | `MessageBus`（已搭建，未接入） | CLI |
| **Nanobot** | `MessageBus` + Channel 插件 | CLI / Telegram / Discord / Slack |
| **Codex CLI** | 单终端 | CLI / IDE 插件 |
| **Claude Code** | 单终端 + IDE | CLI / VS Code |
| **OpenClaw** | Gateway + 多 Channel 路由 | **20+ 渠道**（微信/WhatsApp/Telegram/...） |

> **你的差距**：MessageBus 框架已有，但无实际 Channel 实现

### 2.6 安全与权限

| 框架 | 权限控制 | 执行隔离 | 审计 |
|------|---------|---------|------|
| **my_agent** | ❌ 无 | ❌ 直接执行 | ❌ 无 |
| **Nanobot** | 工作区限制 + 允许列表 | bwrap 沙箱 | 日志 |
| **Codex CLI** | 三级模式（suggest/auto/full） | landlock/seatbelt | 完整日志 |
| **Claude Code** | per-tool 权限门控 + 用户确认 | 沙箱执行 | Schema 验证 |
| **OpenClaw** | DM pairing + 沙箱模式 | Docker/SSH 隔离 | 安全审计 |

> **你的差距**：这是生产化的**最大短板**——Agent 可以无限制执行任何命令

### 2.7 错误恢复与韧性

| 框架 | 空回复重试 | 截断续写 | API 异常处理 | Failover |
|------|-----------|---------|-------------|---------|
| **my_agent** | ❌ | ❌ | ❌ | ❌ |
| **Nanobot** | ✅ 3次重试 | ✅ finish_reason=length | ✅ 指数退避 | ❌ |
| **Codex CLI** | ✅ | ✅ | ✅ | ❌（仅 OpenAI） |
| **Claude Code** | ✅ | ✅ | ✅ 完整错误分类 | ❌ |
| **OpenClaw** | ✅ | ✅ | ✅ | ✅ 多模型自动切换 |

> **你的差距**：任何异常都会直接崩溃

---

## 3. 架构定位图

```mermaid
quadrantChart
    title Agent 框架成熟度 vs 复杂度
    x-axis "简单" --> "复杂"
    y-axis "教学级" --> "生产级"
    quadrant-1 "生产级且复杂"
    quadrant-2 "生产级且简洁"
    quadrant-3 "教学级且简洁"
    quadrant-4 "教学级且复杂"
    "my_agent": [0.15, 0.20]
    "Nanobot": [0.35, 0.65]
    "Codex CLI": [0.60, 0.80]
    "Claude Code": [0.85, 0.95]
    "OpenClaw": [0.90, 0.90]
```

> **你的位置**：左下角（教学级、简洁）。目标：向右上移动到 Nanobot 的位置。

---

## 4. 生产化路线图（4 阶段）

### 🔴 Phase A：安全基线（最优先 | 1-2周）

不做这些就**不能上线**。

| 任务 | 说明 | 参考 |
|------|------|------|
| **A1：工具权限系统** | 每个 Tool 增加 `requires_approval` 属性，危险操作需用户确认 | Claude Code 的 per-tool 权限门控 |
| **A2：沙箱执行** | Shell 命令在受限环境执行（Windows: 受限用户 / WSL bwrap） | Nanobot 的 bwrap、Codex 的 landlock |
| **A3：工作区限制** | 文件操作限定在 `workspace/` 目录内，防止读写系统文件 | Nanobot 的 workspace confinement |
| **A4：输入净化** | 防止 Prompt Injection（用户输入恶意指令操纵 Agent） | OpenClaw 的 DM pairing 机制 |

### 🟡 Phase B：韧性工程（核心价值 | 2-3周）

让 Agent 能**稳定长时间运行**。

| 任务 | 说明 | 参考 |
|------|------|------|
| **B1：错误重试** | API 调用失败时指数退避重试（1s → 2s → 4s → 放弃） | Nanobot runner.py |
| **B2：空回复处理** | LLM 返回空内容时，自动注入 "请继续" 重试最多 3 次 | Claude Code |
| **B3：截断续写** | `finish_reason == "length"` 时自动续写，拼接完整回复 | Nanobot `_snip_history` 后逻辑 |
| **B4：精确 Token 估算** | 引入 `tiktoken` 替代 `len(content)` | 所有生产级框架 |
| **B5：摘要压缩** | 裁剪前用 LLM 对被砍消息做摘要，保留关键信息 | Claude Code AutoCompact |
| **B6：多 Provider Failover** | 主模型失败自动切换备用模型 | OpenClaw Model Failover |

### 🟢 Phase C：功能扩展（差异化 | 3-4周）

让 Agent 变得**真正有用**。

| 任务 | 说明 | 参考 |
|------|------|------|
| **C1：MCP 协议支持** | 实现 MCP Client，接入生态工具（浏览器/数据库/API） | Nanobot + Codex CLI |
| **C2：并发工具执行** | `read_only=True` 的工具用 `asyncio.gather` 并行执行 | Nanobot `_execute_tools` |
| **C3：长期记忆** | 实现 MEMORY.md 自动提取 + Dream 整合机制 | Nanobot SOUL.md / MEMORY.md |
| **C4：子 Agent 编排** | 复杂任务拆分给子 Agent，隔离上下文避免污染 | Claude Code spawn_subagent |
| **C5：Gradio Web Channel** | 通过 MessageBus 接入 Gradio，实现 Web 对话界面 | OpenClaw WebChat |
| **C6：更多工具** | 网页搜索、代码执行、数据库查询等 | 所有框架 |

### 🔵 Phase D：平台化（可选 | 4-8周）

做成**可以给别人用的产品**。

| 任务 | 说明 | 参考 |
|------|------|------|
| **D1：向量记忆** | 历史消息 Embedding + 语义检索召回 | 你之前提到的方向 |
| **D2：多租户** | 多用户 Session 隔离 + 权限管理 | OpenClaw 多 Agent 路由 |
| **D3：可观测性** | 结构化日志 + Metrics + Tracing | 生产标准 |
| **D4：CLI 包装** | `pip install my-agent` + `my-agent run` 命令行工具 | Nanobot `pip install nanobot-ai` |
| **D5：企业微信/钉钉接入** | 通过 MessageBus 对接企业 IM | OpenClaw Channel 架构 |

---

## 5. 推荐优先级排序

```mermaid
gantt
    title 生产化路线图
    dateFormat YYYY-MM-DD
    section Phase A 安全
        工具权限系统     :a1, 2026-05-02, 3d
        沙箱执行         :a2, after a1, 4d
        工作区限制       :a3, after a1, 2d
        输入净化         :a4, after a2, 3d
    section Phase B 韧性
        错误重试         :b1, after a4, 2d
        空回复处理       :b2, after b1, 2d
        截断续写         :b3, after b2, 3d
        精确Token估算    :b4, after b3, 2d
        摘要压缩         :b5, after b4, 4d
    section Phase C 功能
        MCP协议支持      :c1, after b5, 7d
        并发工具执行     :c2, after b5, 3d
        Gradio Web UI    :c5, after c2, 4d
    section Phase D 平台
        向量记忆         :d1, after c5, 7d
        CLI打包          :d4, after c5, 3d
```

---

## 6. 一句话总结

> **你已经拥有了所有生产级 Agent 的骨架（循环 + 工具 + Provider + 治理 + 记忆 + 消息总线），接下来要做的不是加功能，而是加"防护装甲"——安全、重试、Failover。这是从 Demo 到 Production 的真正鸿沟。**
