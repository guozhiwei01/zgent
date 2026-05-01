"""
记忆系统

职责：Markdown 长期记忆 + LLM 自动压缩
要点：
- MEMORY.md 作为 Agent 的笔记本
- load() / save() / append(note)
- auto_compact(): 保留最近 N 条 + LLM 摘要旧消息
- 不需要向量数据库
"""
