"""
工具注册表

职责：全局注册、按名称查找、按 read_only 分批
要点：
- register(tool) / get(name)
- get_openai_schemas() → 所有工具的 schema 列表
- partition_batches() → 连续只读合并，非只读单独一批
- execute(name, **kwargs) → 执行并捕获异常
"""
"""Phase 2: 工具注册表 —— 对照 nanobot/agent/tools/registry.py"""
from typing import Any
from .base import BaseTool


class ToolRegistry:
    def __init__(self):
        self.tools: dict[str, BaseTool] = {}
    
    def register(self, tool: BaseTool):
        """注册工具"""
        if tool.name in self.tools:
            print(f"工具{tool.name}已存在")
        self.tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self.tools.get(name)

    def get_definitions(self)->list[dict[str,Any]]:
        return [t.to_schema() for t in self.tools.values()]   
    
    async def execute(self,name:str,params:dict[str,Any])->str:
        """执行工具"""
        tool = self.tools.get(name)
        if not tool:
            return f"Error: tool {name} not found.Available tools: {list(self.tools.keys())}"

        try:
            return await tool.execute(**params)
        except Exception as e:
            #关键设计：错误后引导LLM换思路
            return f"Error:{e}\n\n[Analyze the error and try a different approach.]"
            