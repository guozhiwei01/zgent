"""
Tool 基类

职责：定义工具的核心抽象
要点：
- name, description, parameters (JSON Schema)
- read_only 属性 → 用于并发分批
- execute() 抽象方法
- to_openai_schema() → 转 OpenAI function calling 格式
- 失败时 append 引导提示让 LLM 换思路
"""

"""Phase 2:Tool抽象基类"""

from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseTool(ABC):
    """所有工具的基类——对照nanobot/agent/tools/base.py"""
    
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def description(self) -> str: ...

    @property
    @abstractmethod
    def parameters(self) -> Dict[str, Any]: ...

    @property
    @abstractmethod
    def read_only(self) -> bool: ...

    @abstractmethod
    def execute(self, **kwargs) -> str: ...

    def to_schema(self):
        return {
            "type": "function",    
            "function": {           
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
 
        
        