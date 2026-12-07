"""Progressive Disclosure Skill Router for MY AI STUDIO."""
import re
from pathlib import Path
from typing import Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parents[3]
SKILLS_DIR = ROOT_DIR / "skills"


def discover_skills() -> List[Dict[str, str]]:
    """Stage 1: Scan SKILL.md frontmatter (name, description) without loading full bodies."""
    if not SKILLS_DIR.exists():
        return []
    items: List[Dict[str, str]] = []
    for skill_file in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = skill_file.read_text(encoding="utf-8", errors="ignore")
        name_match = re.search(r"^name:\s*(.+)$", text, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", text, re.MULTILINE)
        items.append({
            "id": skill_file.parent.name,
            "name": name_match.group(1).strip() if name_match else skill_file.parent.name,
            "description": desc_match.group(1).strip() if desc_match else "",
            "path": str(skill_file.relative_to(ROOT_DIR)),
        })
    return items


def load_skill_body(skill_id: str) -> Optional[str]:
    """Stage 2: Selectively load full SKILL.md content only when activated."""
    target = (SKILLS_DIR / skill_id / "SKILL.md").resolve()
    if not str(target).startswith(str(SKILLS_DIR.resolve())) or not target.exists():
        return None
    return target.read_text(encoding="utf-8")
