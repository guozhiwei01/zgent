"""
Provider 抽象基类

职责：定义 Message / ModelResponse / Provider 三个核心类型
要点：
- Message: role, content, tool_calls, tool_call_id → to_dict()
- ModelResponse: content, tool_calls, finish_reason → should_execute_tools / is_truncated
- Provider(ABC): chat() 抽象方法
"""

"""providers/base.py —— 对照 nanobot/providers/base.py"""

from abc import ABC,abstractmethod
from typing import Any
from dataclasses import dataclass

@dataclass
class LLMResponse:
    content:str
    tool_calls:list[dict]
    finish_reason:str
    usage:dict[str,int]

    @property
    def should_execute_tools(self)->bool:
        return bool(self.tool_calls) and self.finish_reason != "error"

class LLMProvider(ABC):
    @abstractmethod
    async def chat(self,messages,tools,model)->LLMResponse: ...

class OpenAICompatibleProvider(LLMProvider):
    """一个 Provider 搞定所有 OpenAI 兼容接口"""
    def __init__(self,api_key:str,api_base:str,default_model:str):
       from openai import AsyncOpenAI
       self.client = AsyncOpenAI(
           api_key=api_key,
           base_url=api_base
       )
       self.default_model = default_model
    async def chat(self,messages,tools,model=None)->LLMResponse:
        resp = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            tools=tools
        )
        choice = resp.choices[0]
        return LLMResponse(
            content=choice.message.content,
            tool_calls=choice.message.tool_calls or [],
            finish_reason=choice.finish_reason,
            usage=dict(resp.usage) if resp.usage else {},
        )
        
    
    
    
