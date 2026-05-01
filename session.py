"""
会话管理

职责：用 JSONL 持久化对话历史
要点：
- sessions/<key>.jsonl，每行一条 JSON 消息
- load() / append(msg) / get_history() / clear()
- 损坏行容错（跳过 JSONDecodeError）
"""

"""session.py —— 对照 nanobot/session/manager.py"""
import json
from pathlib import Path
from dataclasses import dataclass,field

@dataclass
class Session:
    key:str
    messages:list[dict] = field(default_factory=list)

    def add_message(self,message:dict):
        self.messages.append(message)
    def get_history(self,max_messages:int = 50) -> list[dict]:
        return self.messages[-max_messages:]
    
    

class SessionManager:
    def __init__(self,workspace:Path):
        self.session_dir = workspace / "sessions"
        self.session_dir.mkdir(parents=True,exist_ok=True)

    def get_or_create(self,key:str) -> Session:
        path = self.session_dir / f"{key}.jsonl"
        session = Session(key=key)
        if path.exists():
          for line in path.read_text(encoding="utf-8").splitlines():
            if line:
                session.messages.append(json.loads(line))
        return session

    def save(self,session:Session):
        path = self.session_dir / f"{session.key}.jsonl"
        with path.open("w",encoding="utf-8") as f:
            for msg in session.messages:
                f.write(json.dumps(msg,ensure_ascii=False)+"\n")
    
   