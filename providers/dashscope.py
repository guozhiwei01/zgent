"""
DashScope Provider 实现

职责：用 openai SDK 通过兼容接口调用通义千问
要点：
- AsyncOpenAI(api_key=..., base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
- chat() 实现：构建请求 → 调 API → 解析 response
- 解析 tool_calls / finish_reason / usage
"""
from .base import OpenAICompatibleProvider

class DashScopeProvider(OpenAICompatibleProvider):
    def __init__(self,api_key:str):
        super().__init__(
            api_key=api_key,
            api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            default_model="qwen3.6-plus"
        )
