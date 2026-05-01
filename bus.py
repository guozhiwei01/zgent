"""
消息总线

职责：发布/订阅模式，解耦 Agent 核心与展示层
要点：
- EventType 枚举（AGENT_START/END, TOOL_START/END, USER/AGENT_MESSAGE 等）
- Event 数据类（type, data, timestamp）
- MessageBus: subscribe(type, handler) / emit(event)
- CLI / Web / API 各自订阅，Agent 核心不关心展示
"""
"""bus.py —— 对照 nanobot/bus/queue.py"""

import asyncio
from dataclasses import dataclass

@dataclass
class InboundMessage:
    channel:str
    sender_id:str
    chat_id:str
    content:str

@dataclass
class OutboundMessage:  
    channel:str
    chat_id:str
    content:str

class MessageBus:
    def __init__(self):
        self.inbound = asyncio.Queue()
        self.outbound = asyncio.Queue()
    async def publish_inbound(self,msg:InboundMessage):
        await self.inbound.put(msg)
    
    async def consume_inbound(self)->InboundMessage:
        return await self.inbound.get()
        
    async def publish_outbound(self,msg:OutboundMessage):
        await self.outbound.put(msg)
    

