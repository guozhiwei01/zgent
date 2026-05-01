"""
Agent 核心循环 — 整个项目的心脏

职责：一个 for 循环实现完整的 Agent 行为
要点：
- __init__: 初始化所有子系统（provider, tools, context, session, memory, governor, bus）
- run(user_input) → str: 对外主入口
- _loop(): 核心循环
    for iteration in range(max_iterations):
        1. 构建上下文 (context_builder + governor)
        2. 调 LLM (provider.chat)
        3. if tool_calls → 执行工具 → continue
        4. if 空回复 → 重试
        5. if 截断 → 续写
        6. break → 返回最终回复
- _execute_tools(): 按 read_only 分批，只读并发，有副作用串行
"""

"""Phase 1:最小可运行的Agent——证明Agent的本质"""
import asyncio,json
from pathlib import Path
from dotenv import load_dotenv,find_dotenv
load_dotenv(find_dotenv())
import os
from .tools.registry import ToolRegistry
from .tools.shell import ExecTool
from .tools.file import ReadFileTool
from .providers.dashscope import DashScopeProvider
from .skills import ContextBuilder
from .session import SessionManager
from .governance import ContextGovernance




class Agent:
    def __init__(self,provider:DashScopeProvider):
        self.provider = provider    
        self.tools = ToolRegistry()
        self.max_iterations = 10
        workspace = Path(__file__).parent / "workspace"
        self.context = ContextBuilder(workspace=workspace)
        self.session_mgr = SessionManager(workspace)
        self.governor = ContextGovernance()
        #注册工具
        self.tools.register(ExecTool())
        self.tools.register(ReadFileTool())
        
    async def run(self, user_input: str, session_key: str = "default") -> str:
        # 加载或创建会话
        session = self.session_mgr.get_or_create(session_key)
        
        # 构建 messages：system + 历史 + 新输入
        system_msg = {"role": "system", "content": self.context.build_system_prompt()}
        user_msg = {"role": "user", "content": user_input}
        session.add_message(user_msg)
        
        messages = [system_msg] + session.get_history()
        
        for iteration in range(self.max_iterations):
            # ★ 每次调 LLM 前先治理消息
            governed_messages = self.governor.govern(messages)
            response = await self.provider.chat(
                messages=governed_messages,
                tools=self.tools.get_definitions()
            )
            if not response.should_execute_tools:
                # 保存 assistant 回复到 session
                session.add_message({"role": "assistant", "content": response.content})
                self.session_mgr.save(session)
                return response.content
            
            assistant_msg = {
                "role": "assistant",
                "content": response.content,
                "tool_calls": [tc.model_dump() for tc in response.tool_calls] if response.tool_calls else None
            }
            messages.append(assistant_msg)
            session.add_message(assistant_msg)
            
            for tool_call in response.tool_calls:
                args = json.loads(tool_call.function.arguments)
                result = await self.tools.execute(tool_call.function.name, args)
                tool_msg = {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                }
                messages.append(tool_msg)
                session.add_message(tool_msg)
        
        self.session_mgr.save(session)
        return "Max iterations reached"



if __name__ == "__main__":
    provider = DashScopeProvider(api_key=os.getenv("DASHSCOPE_API_KEY"))
    agent = Agent(provider)
    
    async def main():
        while True:
            q = input("\n你:")
            if q.strip().lower() in ["exit", "quit"]:
                break
            response = await agent.run(q)
            print("🤖", response)
    
    asyncio.run(main())


            

    