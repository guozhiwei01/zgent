"""
上下文治理

职责：每次调 LLM 前自动治理消息列表
要点 - 五步流水线：
1. drop_orphan_tool_results  → 删孤立 tool result
2. backfill_missing_results  → 补缺失的 tool result
3. microcompact              → 截断过大输出
4. apply_budget              → token 预算控制
5. snip_history              → 裁剪历史（保留首尾）
"""
"""governance.py —— 对照 nanobot/agent/runner.py 的上下文治理"""

class ContextGovernance:
    def __init__(self,max_context_tokens:int = 50000,max_tool_result_chars:int=30000):
        self.max_context_tokens = max_context_tokens
        self.max_tool_result_chars = max_tool_result_chars
    
    def govern(self, messages:list[dict]) -> list[dict]:
        """治理链：修复 → 压缩 → 裁剪"""
        messages =self._fix_orphan_tool_result(messages)
        messages = self._truncate_tool_results(messages)
        messages = self._snip_history(messages)
        return messages

    def _fix_orphan_tool_result(self,messages):
        """删除孤立的 tool result(没有前置的 tool_call)"""
        valid_ids = set()
        for msg in messages:
           if msg.get("tool_calls"):
                for tc in msg["tool_calls"]:
                    valid_ids.add(tc.get("id"))
        return [msg for msg in messages 
                if msg.get("role") != "tool" or msg.get("tool_call_id") in valid_ids]

    def _truncate_tool_results(self,messages):
        """截断过大的工具返回结果"""
        result = []
        for msg in messages:
            if msg.get("role") == "tool":
                content = msg.get("content","")
                if len(content) > self.max_tool_result_chars:
                    msg = dict(msg)
                    msg["content"] = content[:self.max_tool_result_chars] + "\n...[TRUNCATED]..."
            result.append(msg)
        return result

    def _snip_history(self,messages):
        """保留 system + 最近的消息，中间的裁掉"""
        # 粗略估算：1个字符 ≈ 1个token
        total = sum(len(str(m.get("content",""))) for m in messages)
        if total <= self.max_context_tokens:
            return messages
        # 保留第一条(system) + 最近10条
        system = messages[:1]
        recent = messages[-10:]
        snip_notice = {"role": "system", "content": "[部分历史消息已裁剪以节省上下文空间]"} 
        return system + [snip_notice] + recent    
            
                    

        
       