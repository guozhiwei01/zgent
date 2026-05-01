"""
Shell 执行工具

职责：在子进程中执行 Shell 命令
要点：
- read_only = False（有副作用，不能并发）
- asyncio.create_subprocess_shell 异步执行
- 超时保护（asyncio.wait_for）
- 结果过大时截断
"""
"""tools/shell.py —— 对照 nanobot/agent/tools/shell.py"""

import asyncio
from .base import BaseTool


class ExecTool(BaseTool):
    @property
    def name(self) -> str:
        return "exec"

    @property
    def description(self) -> str:
        return "Execute a shell command and return output"

    @property
    def parameters(self):
        return {
            "type": "object",
            "properties": {
                "cmd": {
                    "type": "string",
                    "description": "Shell command to execute"
                }
            },
            "required": ["cmd"]
        }
    @property
    def read_only(self) -> bool:
        return False


    async def execute(self, **kwargs) -> str:
        """执行Shell命令"""
        cmd = kwargs.get("cmd","" )
        try:
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)
            output = stdout.decode() or stderr.decode() or "(empty)"
            #关键设计：截断过大的输出（Phase 6会细化）
            if len(output) > 10000:
                output = output[:10000] + "\n...[truncated]..."
            
            return output
        except asyncio.TimeoutError:
            return f"Error: Command timeout after 10 seconds. (This may be due to a long-running process or a request that is too complex. Please try a simpler command.)"
        except Exception as e:
            return f"Error: {e}"
