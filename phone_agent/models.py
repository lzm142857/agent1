from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
import time

# 通用需求数据结构
@dataclass
class UserRequirement:
    """用户需求/语音需求通用结构"""
    requirement_type: str  # 需求类型：查询、操作、建议等
    content: str  # 需求内容
    priority: int  # 优先级：1-5，5为最高
    timestamp: float
    confidence: float  # 置信度
    # 语音专用字段
    emotion: Optional[str] = None  # 情感状态
    urgency: Optional[str] = None  # 紧急程度
    category: Optional[str] = None  # 需求类别
    keywords: Optional[List[str]] = field(default_factory=list)
    original_text: Optional[str] = None  # 原始语音转文字


@dataclass
class UserInformation:
    """用户信息"""
    user_id: str
    session_id: str
    input_history: List[str]  # 输入历史
    requirements: List[UserRequirement]  # 需求历史
    preferences: Dict[str, Any]  # 用户偏好
    created_at: float
    updated_at: float


@dataclass
class AgentOutput:
    """Agent输出结果（文本/语音通用）"""
    session_id: str
    user_id: Optional[str] = None
    analysis_results: Optional[List[Any]] = field(default_factory=list)
    identified_requirements: Optional[List[UserRequirement]] = field(default_factory=list)
    user_information: Optional[UserInformation] = None
    recommendations: Optional[List[str]] = field(default_factory=list)
    actions_taken: Optional[List[str]] = field(default_factory=list)
    thinking_results: Optional[List[Any]] = field(default_factory=list)
    text_output: str = ""
    voice_output: str = ""
    timestamp: float = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
        if self.thinking_results is None:
            self.thinking_results = []


# 兼容VoiceAgent的输出结构
@dataclass
class VoiceOutput:
    """语音输出结果（兼容AgentOutput）"""
    session_id: str
    requirements: List[UserRequirement]
    summary: str  # 需求总结
    recommendations: List[str]
    next_actions: List[str]
    timestamp: float = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()