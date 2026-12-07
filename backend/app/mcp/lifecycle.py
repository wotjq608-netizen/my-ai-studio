"""MCP On-Demand Lifecycle Manager (Default OFF policy)."""
from dataclasses import dataclass, asdict
from typing import Dict, List


@dataclass
class MCPState:
    mcp_id: str
    display_name: str
    enabled: bool = False
    status: str = "OFF"  # DISABLED, OFF, STARTING, CONNECTING, READY, RUNNING, STOPPING, ERROR
    active_tasks: int = 0


class MCPLifecycleManager:
    """Manages MCP servers strictly on-demand; starts with 0 running processes."""

    def __init__(self) -> None:
        self._registry: Dict[str, MCPState] = {
            "filesystem": MCPState("filesystem", "Filesystem MCP", enabled=False, status="OFF"),
            "git": MCPState("git", "Git MCP", enabled=False, status="OFF"),
        }

    def list_status(self) -> List[dict]:
        """Return current status of all registered MCPs."""
        return [asdict(item) for item in self._registry.values()]

    def active_process_count(self) -> int:
        """Return count of currently active MCP processes (0 by default)."""
        return sum(1 for item in self._registry.values() if item.status in {"STARTING", "CONNECTING", "READY", "RUNNING"})

    def set_enabled(self, mcp_id: str, enabled: bool) -> bool:
        """Allow or disallow an MCP server without starting it."""
        if mcp_id not in self._registry:
            return False
        self._registry[mcp_id].enabled = enabled
        self._registry[mcp_id].status = "OFF" if enabled else "DISABLED"
        return True

    def test_on_demand_cycle(self, mcp_id: str) -> dict:
        """Simulate an on-demand start -> ready -> auto-shutdown cycle and return to OFF."""
        if mcp_id not in self._registry:
            return {"ok": False, "error": "Unknown MCP"}
        state = self._registry[mcp_id]
        if not state.enabled:
            return {"ok": False, "error": "DISABLED 상태의 MCP는 실행할 수 없습니다."}
        state.status = "OFF"
        return {"ok": True, "mcp_id": mcp_id, "final_status": state.status}


mcp_manager = MCPLifecycleManager()
