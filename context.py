"""
上下文构建器

职责：将 system prompt + skills + memory + 历史消息组装成完整 messages
要点：
- set_system_prompt() / add_skill_content() / set_memory()
- build_messages(history) → [system_msg, ...history]
"""
