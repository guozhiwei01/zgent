# 🛠️ 手敲 Nanobot：从零实现 Agent 框架

> 目标：用 7 个阶段，从一个 30 行的最小 Agent 循环，逐步构建出完整的 Nanobot 架构

---

## 总体路线图

```mermaid
graph LR
    P1["Phase 1<br/>最小循环<br/>30行"] --> P2["Phase 2<br/>工具系统<br/>+Tool类"]
    P2 --> P3["Phase 3<br/>Provider<br/>+多模型"]
    P3 --> P4["Phase 4<br/>上下文<br/>+Skill"]
    P4 --> P5["Phase 5<br/>会话记忆<br/>+Session"]
    P5 --> P6["Phase 6<br/>韧性工程<br/>+治理"]
    P6 --> P7["Phase 7<br/>多Channel<br/>+MessageBus"]
    
    style P1 fill:#6bcb77,color:#fff
    style P2 fill:#6bcb77,color:#fff
    style P3 fill:#ffd93d,color:#333
    style P4 fill:#ffd93d,color:#333
    style P5 fill:#ff6b6b,color:#fff
    style P6 fill:#ff6b6b,color:#fff
    style P7 fill:#9b59b6,color:#fff
```

| 阶段 | 学到什么 | 代码量 | 难度 |
|------|---------|--------|------|
| Phase 1 | Agent 的本质就是一个循环 | ~30 行 | ⭐ |
| Phase 2 | 工具注册与执行机制 | ~150 行 | ⭐⭐ |
| Phase 3 | Provider 抽象与多模型支持 | ~200 行 | ⭐⭐ |
| Phase 4 | Skill/Prompt 上下文组装 | ~250 行 | ⭐⭐⭐ |
| Phase 5 | 会话持久化与记忆 | ~200 行 | ⭐⭐⭐ |
| Phase 6 | 上下文治理与错误恢复 | ~300 行 | ⭐⭐⭐⭐ |
| Phase 7 | MessageBus 与多 Channel | ~300 行 | ⭐⭐⭐⭐ |

---

## 项目结构（最终形态）

```
my_agent/
├── agent.py           # Phase 1: 核心循环
├── tools/
│   ├── base.py        # Phase 2: Tool 基类
│   ├── registry.py    # Phase 2: 工具注册表
│   ├── shell.py       # Phase 2: Shell 执行工具
│   └── file.py        # Phase 2: 文件读写工具
├── providers/
│   ├── base.py        # Phase 3: Provider 抽象
│   └── dashscope.py   # Phase 3: DashScope 实现
├── context.py         # Phase 4: 上下文构建
├── skills.py          # Phase 4: Skill 加载器
├── session.py         # Phase 5: 会话管理
├── memory.py          # Phase 5: 记忆系统
├── governance.py      # Phase 6: 上下文治理
├── bus.py             # Phase 7: 消息总线
├── config.py          # 配置管理
├── workspace/
│   └── skills/
│       └── chatbi/
│           └── SKILL.md
└── main.py            # 入口
```

---

## Phase 1：最小 Agent 循环（30 行）

> **核心领悟：Agent 就是一个 while 循环**

```python
"""Phase 1: 最小可运行的 Agent —— 证明 Agent 的本质"""
import json
from openai import OpenAI

client = OpenAI(
    api_key="sk-xxx",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# 唯一的工具：执行 Shell 命令
tools = [{
    "type": "function",
    "function": {
        "name": "exec",
        "description": "Execute a shell command",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}]

def run_agent(user_message: str):
    messages = [
        {"role": "system", "content": "你是一个有Shell访问能力的AI助手。"},
        {"role": "user", "content": user_message},
    ]
    
    # 核心循环：这就是整个 Agent 的本质
    for _ in range(10):  # 最多 10 轮工具调用
        response = client.chat.completions.create(
            model="qwen-plus", messages=messages, tools=tools,
        )
        msg = response.choices[0].message
        
        # 没有工具调用 → 返回最终回复
        if not msg.tool_calls:
            print(f"🤖 {msg.content}")
            return msg.content
        
        # 有工具调用 → 执行工具 → 继续循环
        messages.append(msg.model_dump())
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            print(f"🔧 exec: {args['command']}")
            import subprocess
            result = subprocess.run(
                args["command"], shell=True, capture_output=True, text=True,
            )
            output = result.stdout or result.stderr or "(empty)"
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": output,
            })

# 测试
if __name__ == "__main__":
    while True:
        q = input("\n你: ")
        if q.strip().lower() in ("exit", "quit"):
            break
        run_agent(q)
```

**手敲这 30 行之后你就理解了**：所有 Agent 框架（LangChain、qwen-agent、nanobot、OpenClaw、Claude Code）的核心都是这个循环。剩下的几千行代码都是在这个循环上加"装修"。

### 练习
- [ ] 手敲运行，问 Agent "查看当前目录有哪些文件"
- [ ] 尝试多轮工具调用：问 "创建一个 hello.txt，写入你好，然后读出来验证"
- [ ] 思考：为什么需要 `for _ in range(10)` 限制？不限制会怎样？

---

## Phase 2：工具系统（Tool 基类 + Registry）

> **核心领悟：Tool = 名字 + 描述 + 参数Schema + 执行函数**

### 2.1 Tool 基类 (`tools/base.py`)

```python
"""Phase 2: Tool 抽象基类"""
from abc import ABC, abstractmethod
from typing import Any

class Tool(ABC):
    """所有工具的基类 —— 对照 nanobot/agent/tools/base.py"""
    
    @property
    @abstractmethod
    def name(self) -> str: ...
    
    @property
    @abstractmethod
    def description(self) -> str: ...
    
    @property
    @abstractmethod
    def parameters(self) -> dict[str, Any]: ...
    
    @property
    def read_only(self) -> bool:
        """只读工具可以并发执行（Phase 6 用到）"""
        return False
    
    @abstractmethod
    async def execute(self, **kwargs) -> str: ...
    
    def to_schema(self) -> dict[str, Any]:
        """生成 OpenAI function calling 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
```

### 2.2 工具注册表 (`tools/registry.py`)

```python
"""Phase 2: 工具注册表 —— 对照 nanobot/agent/tools/registry.py"""
from typing import Any
from tools.base import Tool

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}
    
    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool
    
    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)
    
    def get_definitions(self) -> list[dict[str, Any]]:
        """返回所有工具的 OpenAI schema，供 LLM 使用"""
        return [t.to_schema() for t in self._tools.values()]
    
    async def execute(self, name: str, params: dict) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found. Available: {list(self._tools.keys())}"
        try:
            result = await tool.execute(**params)
            return result
        except Exception as e:
            # 关键设计：错误后引导 LLM 换思路
            return f"Error: {e}\n\n[Analyze the error and try a different approach.]"
```

### 2.3 实现具体工具

```python
"""tools/shell.py —— 对照 nanobot/agent/tools/shell.py"""
import asyncio
from tools.base import Tool

class ExecTool(Tool):
    @property
    def name(self): return "exec"
    
    @property
    def description(self): return "Execute a shell command and return output"
    
    @property
    def parameters(self):
        return {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Shell command to run"},
            },
            "required": ["command"],
        }
    
    async def execute(self, command: str) -> str:
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        output = stdout.decode() or stderr.decode() or "(empty)"
        # 关键设计：截断过大的输出（Phase 6 会细化）
        if len(output) > 10000:
            output = output[:10000] + "\n...[truncated]"
        return output
```

```python
"""tools/file.py —— 对照 nanobot/agent/tools/filesystem.py"""
from tools.base import Tool

class ReadFileTool(Tool):
    @property
    def name(self): return "read_file"
    
    @property
    def description(self): return "Read the contents of a file"
    
    @property
    def parameters(self):
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path to read"},
            },
            "required": ["path"],
        }
    
    @property
    def read_only(self): return True  # 可并发
    
    async def execute(self, path: str) -> str:
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error reading {path}: {e}"
```

### 2.4 重写 Agent 循环使用 Registry

```python
"""agent.py —— Phase 2 版本：用 ToolRegistry 替代硬编码"""
import asyncio, json
from openai import OpenAI
from tools.registry import ToolRegistry
from tools.shell import ExecTool
from tools.file import ReadFileTool

class Agent:
    def __init__(self, client: OpenAI, model: str = "qwen-plus"):
        self.client = client
        self.model = model
        self.tools = ToolRegistry()
        self.max_iterations = 10
        
        # 注册工具 —— 对照 AgentLoop._register_default_tools()
        self.tools.register(ExecTool())
        self.tools.register(ReadFileTool())
    
    async def run(self, user_message: str) -> str:
        messages = [
            {"role": "system", "content": "你是一个AI助手。"},
            {"role": "user", "content": user_message},
        ]
        
        for iteration in range(self.max_iterations):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools.get_definitions(),  # 从 Registry 获取
            )
            msg = response.choices[0].message
            
            if not msg.tool_calls:
                return msg.content or ""
            
            messages.append(msg.model_dump())
            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments)
                print(f"  🔧 {tc.function.name}({args})")
                # 通过 Registry 执行 —— 不再硬编码
                result = await self.tools.execute(tc.function.name, args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })
        
        return "达到最大迭代次数"
```

### 练习
- [ ] 手敲 Tool 基类和 Registry
- [ ] 实现 `WriteFileTool` 和 `ListDirTool`
- [ ] 思考：`read_only` 属性有什么用？什么工具应该标记为 `read_only`？
- [ ] 挑战：实现一个 `GrepTool`（搜索文件内容）

---

## Phase 3：Provider 抽象

> **核心领悟：Provider = OpenAI 兼容接口 + 少量适配**

```python
"""providers/base.py —— 对照 nanobot/providers/base.py"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[Any]
    finish_reason: str
    usage: dict[str, int]
    
    @property
    def should_execute_tools(self) -> bool:
        return bool(self.tool_calls) and self.finish_reason != "error"

class LLMProvider(ABC):
    @abstractmethod
    async def chat(self, messages, tools, model) -> LLMResponse: ...

class OpenAICompatibleProvider(LLMProvider):
    """一个 Provider 搞定所有 OpenAI 兼容接口"""
    def __init__(self, api_key: str, api_base: str, default_model: str):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=api_key, base_url=api_base)
        self.default_model = default_model
    
    async def chat(self, messages, tools, model=None) -> LLMResponse:
        resp = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            tools=tools or None,
        )
        choice = resp.choices[0]
        return LLMResponse(
            content=choice.message.content,
            tool_calls=choice.message.tool_calls or [],
            finish_reason=choice.finish_reason,
            usage=dict(resp.usage) if resp.usage else {},
        )
```

```python
"""providers/dashscope.py"""
from providers.base import OpenAICompatibleProvider

class DashScopeProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            default_model="qwen-plus",
        )
```

### 练习
- [ ] 手敲 Provider，用 DashScope 跑通
- [ ] 思考：为什么 Nanobot 移除了 litellm，改用原生 SDK？
- [ ] 挑战：加一个 `OllamaProvider`（本地模型）

---

## Phase 4：上下文构建 + Skill 系统

> **核心领悟：Skill 是 Markdown，不是代码**

```python
"""skills.py —— 对照 nanobot/agent/skills.py"""
from pathlib import Path
import yaml

class SkillsLoader:
    def __init__(self, workspace: Path):
        self.skills_dir = workspace / "skills"
    
    def list_skills(self) -> list[dict]:
        skills = []
        if not self.skills_dir.exists():
            return skills
        for skill_dir in self.skills_dir.iterdir():
            skill_file = skill_dir / "SKILL.md"
            if skill_file.exists():
                meta, content = self._parse_skill(skill_file)
                skills.append({
                    "name": meta.get("name", skill_dir.name),
                    "description": meta.get("description", ""),
                    "content": content,
                })
        return skills
    
    def _parse_skill(self, path: Path) -> tuple[dict, str]:
        """解析 YAML frontmatter + Markdown 内容"""
        text = path.read_text(encoding="utf-8")
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                meta = yaml.safe_load(parts[1]) or {}
                return meta, parts[2].strip()
        return {}, text

class ContextBuilder:
    """对照 nanobot/agent/context.py"""
    BOOTSTRAP_FILES = ["AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md"]
    
    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.skills = SkillsLoader(workspace)
    
    def build_system_prompt(self) -> str:
        parts = []
        
        # 1. Bootstrap 文件（身份/行为/工具说明）
        for filename in self.BOOTSTRAP_FILES:
            path = self.workspace / filename
            if path.exists():
                parts.append(path.read_text(encoding="utf-8"))
        
        # 2. Skills 注入
        for skill in self.skills.list_skills():
            parts.append(f"# Skill: {skill['name']}\n{skill['content']}")
        
        return "\n\n---\n\n".join(parts) if parts else "你是一个AI助手。"
```

### 练习
- [ ] 创建 `workspace/skills/chatbi/SKILL.md`，把 ChatBI 的指令放进去
- [ ] 创建 `workspace/AGENTS.md`，定义 Agent 的行为准则
- [ ] 验证 Skill 内容是否正确注入到 System Prompt
- [ ] 思考：为什么用 Markdown 而不是 Python 来定义 Skill？

---

## Phase 5：会话与记忆

> **核心领悟：记忆 = 文件，不需要向量数据库**

```python
"""session.py —— 对照 nanobot/session/manager.py"""
import json
from pathlib import Path
from dataclasses import dataclass, field

@dataclass
class Session:
    key: str
    messages: list[dict] = field(default_factory=list)
    
    def add_message(self, message: dict):
        self.messages.append(message)
    
    def get_history(self, max_messages: int = 50) -> list[dict]:
        return self.messages[-max_messages:]

class SessionManager:
    def __init__(self, workspace: Path):
        self.sessions_dir = workspace / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
    
    def get_or_create(self, key: str) -> Session:
        path = self.sessions_dir / f"{key}.jsonl"
        session = Session(key=key)
        if path.exists():
            for line in path.read_text(encoding="utf-8").strip().split("\n"):
                if line:
                    session.messages.append(json.loads(line))
        return session
    
    def save(self, session: Session):
        path = self.sessions_dir / f"{session.key}.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for msg in session.messages:
                f.write(json.dumps(msg, ensure_ascii=False) + "\n")
```

### 练习
- [ ] 实现会话持久化，重启后能继续对话
- [ ] 思考：为什么用 JSONL 而不是 SQLite？
- [ ] 挑战：实现 `memory/MEMORY.md` 长期记忆

---

## Phase 6：韧性工程（上下文治理）

> **核心领悟：这才是 Claude Code 真正的秘密武器**

### 6.1 governance.py

```python
"""governance.py —— 对照 nanobot/agent/runner.py 的上下文治理"""

class ContextGovernance:
    """每次调 LLM 前，自动治理消息列表"""
    
    def __init__(self, max_context_tokens: int = 120000, max_tool_result_chars: int = 30000):
        self.max_context_tokens = max_context_tokens
        self.max_tool_result_chars = max_tool_result_chars
    
    def govern(self, messages: list[dict]) -> list[dict]:
        """治理链：修复 → 截断 → 裁剪"""
        messages = self._fix_orphan_tool_results(messages)
        messages = self._truncate_tool_results(messages)
        messages = self._snip_history(messages)
        return messages
    
    def _fix_orphan_tool_results(self, messages):
        """删除没有对应 tool_call 的孤立 tool 消息"""
        valid_ids = set()
        for msg in messages:
            if msg.get("tool_calls"):
                for tc in msg["tool_calls"]:
                    valid_ids.add(tc["id"])
        return [m for m in messages
                if m.get("role") != "tool" or m.get("tool_call_id") in valid_ids]
    
    def _truncate_tool_results(self, messages):
        """截断过大的工具返回结果"""
        result = []
        for msg in messages:
            if msg.get("role") == "tool":
                content = msg.get("content", "")
                if len(content) > self.max_tool_result_chars:
                    msg = dict(msg)
                    msg["content"] = content[:self.max_tool_result_chars] + "\n...[TRUNCATED]..."
            result.append(msg)
        return result
    
    def _snip_history(self, messages):
        """保留 system + 最近的消息，中间的裁掉"""
        # 粗略估算：1个字符 ≈ 1个token
        total = sum(len(str(m.get("content", ""))) for m in messages)
        if total <= self.max_context_tokens:
            return messages
        
        # 保留第一条(system) + 最近10条
        system = messages[:1]
        recent = messages[-10:]
        snip_notice = {"role": "system", "content": "[部分历史消息已裁剪以节省上下文空间]"}
        return system + [snip_notice] + recent
```

### 6.2 在 agent.py 中接入 governance

```python
# 1. 新增 import
from .governance import ContextGovernance

# 2. 在 __init__ 中初始化
self.governor = ContextGovernance()

# 3. 在 run() 的 for 循环内，调 LLM 之前加一行治理
for iteration in range(self.max_iterations):
    # ★ 关键：每次调 LLM 前先治理消息
    governed_messages = self.governor.govern(messages)
    
    response = await self.provider.chat(
        messages=governed_messages,  # ← 用治理后的 messages
        tools=self.tools.get_definitions()
    )
    # ... 后面不变
```

### 需要实现的韧性特性

| 特性 | 对照源码 | 作用 |
|------|---------|------|
| 孤立 tool 清理 | `runner.py` | 删除没有对应 tool_call 的 tool 消息 |
| 输出截断 | `runner.py` | 工具结果超过 30000 字符时截断 |
| 历史裁剪 | `runner.py` | 上下文超限时只保留首尾 |
| 空回复重试 | `runner.py` L393-L406 | LLM 返回空内容时自动重试 |
| 输出截断续写 | `runner.py` L424-L443 | `finish_reason=length` 时让 LLM 继续 |
| 工具错误引导 | `registry.py` L102 | append hint 让 LLM 换思路 |

### 练习
- [ ] 手敲 governance.py 三个方法
- [ ] 在 agent.py 中接入 governance，调 LLM 前加治理
- [ ] 实现空回复重试（最多 2 次）
- [ ] 挑战：实现工具并发（用 `asyncio.gather`）

---

## Phase 7：MessageBus + 多 Channel（选做）

> **核心领悟：解耦消息路由，Agent 不需要知道消息来自哪里**

```python
"""bus.py —— 对照 nanobot/bus/queue.py"""
import asyncio
from dataclasses import dataclass

@dataclass
class InboundMessage:
    channel: str      # "cli", "telegram", "gradio"
    sender_id: str
    chat_id: str
    content: str

@dataclass
class OutboundMessage:
    channel: str
    chat_id: str
    content: str

class MessageBus:
    def __init__(self):
        self._inbound = asyncio.Queue()
        self._outbound = asyncio.Queue()
    
    async def publish_inbound(self, msg: InboundMessage):
        await self._inbound.put(msg)
    
    async def consume_inbound(self) -> InboundMessage:
        return await self._inbound.get()
    
    async def publish_outbound(self, msg: OutboundMessage):
        await self._outbound.put(msg)
```

### 练习
- [ ] 用 MessageBus 重写 Agent，使其不再直接 `input()/print()`
- [ ] 实现一个 `GradioChannel`，把 ChatBI 的 Gradio UI 接入
- [ ] 挑战：实现 Telegram Channel

---

## 开工建议

1. **每个 Phase 独立可运行**——完成一个阶段，测试通过，再做下一个
2. **先抄后改**——第一遍照着我给的代码敲，第二遍对照 nanobot 源码改进
3. **写注释**——每个关键设计写上"对照 nanobot 的 xxx.py 第 xxx 行"
4. **和 ChatBI 结合**——把你的 `exc_sql`、`arima_stock` 等工具注册进去，用真实场景验证

### 预计耗时

| 阶段 | 时间 | 产出 |
|------|------|------|
| Phase 1-2 | 1 天 | 可运行的 Agent + 工具系统 |
| Phase 3-4 | 1 天 | 多 Provider + Skill 系统 |
| Phase 5 | 半天 | 会话持久化 |
| Phase 6 | 1-2 天 | 生产级韧性（最有价值的部分） |
| Phase 7 | 1 天 | 多 Channel（选做） |

**总计约 4-5 天**，你就能从零造出一个理解透彻的 "my-nanobot"。
