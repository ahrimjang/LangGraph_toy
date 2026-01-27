"""
Core module - LangGraph RAG Agent 핵심 컴포넌트

이 모듈은 지연 import를 사용하여 순환 참조를 방지합니다.
"""

# Config는 순환 참조 없이 항상 사용 가능
from core.config import Config

# 다른 모듈들은 함수 호출 시 지연 import
def get_agent_state():
    from core.state import AgentState
    return AgentState

def create_rag_agent(checkpointer=None):
    from core.graph import create_rag_agent as _create_rag_agent
    return _create_rag_agent(checkpointer)

def run_agent(query: str, session_id: str = None) -> str:
    from core.runner import run_agent as _run_agent
    return _run_agent(query, session_id)

def run_agent_with_trace(query: str, session_id: str = None) -> dict:
    from core.runner import run_agent_with_trace as _run_agent_with_trace
    return _run_agent_with_trace(query, session_id)

def generate_session_id() -> str:
    from core.runner import generate_session_id as _generate_session_id
    return _generate_session_id()

def get_chat_history(session_id: str):
    from core.runner import get_chat_history as _get_chat_history
    return _get_chat_history(session_id)

def get_memory():
    from core.runner import memory
    return memory

# memory property for backward compatibility
class _MemoryProxy:
    @property
    def memory(self):
        from core.runner import memory
        return memory

_proxy = _MemoryProxy()
memory = property(lambda self: get_memory())

# 실제 memory 객체를 모듈 레벨에서 접근 가능하게
def __getattr__(name):
    if name == "memory":
        from core.runner import memory
        return memory
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "Config",
    "create_rag_agent",
    "run_agent",
    "run_agent_with_trace",
    "generate_session_id",
    "get_chat_history",
    "memory",
]
