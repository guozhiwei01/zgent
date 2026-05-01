"""
文件读写工具

职责：文件读取 + 文件写入，两个工具
要点：
- FileReadTool: read_only=True → 可并发
- FileWriteTool: read_only=False → 必须串行
- 路径安全检查、大文件截断、自动建父目录
"""
"""tools/file.py —— 对照 nanobot/agent/tools/filesystem.py"""
from .base import BaseTool


class ReadFileTool(BaseTool):
    @property
    def name(self) -> str:
        return "read_file"
    
    @property
    def description(self) -> str:
        return "Read the content of a file"
    
    @property
    def parameters(self):
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to read"
                }
            },
            "required": ["path"]
        }   
    @property
    def read_only(self) -> bool:
        return True

    async def execute(self,path:str)->str:
        try:
            with open(path,"r",encoding="utf-8",errors="ignore") as f:
                return f.read()
        except Exception as e:
            return f"Error reading {path}: {e}"

    
            
        