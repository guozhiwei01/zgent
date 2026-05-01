"""
Skill 加载器

职责：从 workspace/skills/ 加载 Markdown 说明书
要点：
- Skill = Markdown 文档，不是代码
- 解析 YAML frontmatter（--- 之间的 name/description）
- 扫描子目录下的 SKILL.md 文件
"""
from pathlib import Path
import yaml


class SkillsLoader:
    def __init__(self,workspace:Path):
        self.skills_dir = workspace / "skills"
    def list_skills(self) -> list[str]:
        skills = []
        if not self.skills_dir.exists():
            return skills
        for skill_dir in self.skills_dir.iterdir():
            skill_file = skill_dir / "SKILL.md"
            if skill_file.exists():
                meta, content = self._parse_skill(skill_file)
                skills.append({
                    "name":meta.get("name",skill_dir.name),
                    "description":meta.get("description","No description"),
                    "content":content
                })
        return skills

    def _parse_skill(self,path:Path)->tuple[dict,str]:
        """解析Skill.md，返回前置信息和内容"""
        text = path.read_text(encoding="utf-8")
        if text.startswith("---"):
            parts = text.split("---",2)
            if len(parts) >=3:
                meta = yaml.safe_load(parts[1]) or {}
                return meta,parts[2].strip()
        return {},text
class ContextBuilder:
    """对照 nanobot/agent/context.py"""
    BOOTSTRAP_FILES = ["AGENT.md","SOUL.md","USER.md","TOOLS.md"]
    def __init__(self,workspace:Path):
        self.workspace = workspace
        self.skills = SkillsLoader(workspace)

    def build_system_prompt(self) ->str:
        """构建system Prompt"""
        parts = []
        # 1. Bootstrap 文件（身份/行为/工具说明）
        for filename in self.BOOTSTRAP_FILES:
            path = self.workspace / filename
            if path.exists():
                parts.append(path.read_text(encoding="utf-8"))
        # 2. Skills 注入
        for skill in self.skills.list_skills():
            parts.append(
                f"# Skill:{skill['name']}\n"
                f"{skill['description']}\n"
                f"{skill['content']}\n"
            )
        return "\n\n".join(parts) if parts else "你是一个AI助手"
                

        
            
                
        
    
        