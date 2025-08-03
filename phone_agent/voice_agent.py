#!/usr/bin/env python3
"""
语音Agent主程序
专门处理语音输入，分析用户需求，并输出需求分析结果
"""

import asyncio
import json
import time
import logging
from typing import Dict, Any, List, Optional, Callable, AsyncGenerator
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from collections import deque

from analysis import AdvancedStreamAnalyzer, create_ai_client, AIConfig, create_ai_config_from_env, StreamConfig, AIRequest
from stream_ai_analyzer import AnalysisResult, AnalysisType
from thinking_modes import ThinkingManager, ThinkingConfig, ThinkingMode, ThinkingRequest, ThinkingResult
from input_information import VoiceInput, VoiceRecognitionResult, VoiceRecognitionClient, VoiceRecognitionProvider
from models import UserRequirement, VoiceOutput

logger = logging.getLogger(__name__)


class VoiceSynthesisEngine:
    """语音合成引擎"""
    
    def __init__(self):
        self.is_speaking = False
        
    def speak(self, text: str):
        """语音合成（模拟实现）"""
        try:
            self.is_speaking = True
            logger.info(f"语音合成: {text}")
            # 这里应该集成真实的语音合成服务
            # 目前只是模拟实现
            time.sleep(0.5)  # 模拟合成时间
            return True
        except Exception as e:
            logger.error(f"语音合成异常: {e}")
            return False
        finally:
            self.is_speaking = False


class RequirementAnalyzer:
    """需求分析器"""
    
    def __init__(self, ai_config: AIConfig = None):
        self.ai_config = ai_config or create_ai_config_from_env()
        self.analyzer = AdvancedStreamAnalyzer(ai_config=self.ai_config)
        
    async def analyze_requirement(self, text: str) -> UserRequirement:
        """分析用户需求"""
        try:
            # 使用AI分析
            result = await self.analyzer.analyze_chunk(text)
            if result:
                return self._parse_analysis_result(result, text)
            else:
                # 回退到规则分析
                return self._rule_based_analysis(text)
        except Exception as e:
            logger.error(f"需求分析异常: {e}")
            return self._rule_based_analysis(text)
    
    def _parse_analysis_result(self, result: AnalysisResult, original_text: str) -> UserRequirement:
        """解析AI分析结果"""
        metadata = result.metadata or {}
        
        return UserRequirement(
            requirement_type=metadata.get("type", "查询"),
            content=result.content,
            priority=metadata.get("priority", 3),
            confidence=result.confidence,
            emotion=metadata.get("emotion", "中性"),
            urgency=metadata.get("urgency", "中"),
            category=metadata.get("category", "其他"),
            keywords=metadata.get("keywords", []),
            timestamp=result.timestamp,
            original_text=original_text
        )
    
    def _rule_based_analysis(self, text: str) -> UserRequirement:
        """基于规则的需求分析"""
        text_lower = text.lower()
        
        # 需求类型判断
        if any(word in text_lower for word in ["投诉", "不满", "差", "问题"]):
            requirement_type = "投诉"
            emotion = "消极"
            priority = 4
        elif any(word in text_lower for word in ["帮助", "解决", "修复", "故障"]):
            requirement_type = "技术支持"
            emotion = "中性"
            priority = 3
        elif any(word in text_lower for word in ["如何", "怎么", "设置", "配置"]):
            requirement_type = "咨询"
            emotion = "中性"
            priority = 2
        elif any(word in text_lower for word in ["满意", "好", "感谢", "谢谢"]):
            requirement_type = "反馈"
            emotion = "积极"
            priority = 1
        else:
            requirement_type = "查询"
            emotion = "中性"
            priority = 2
        
        # 紧急程度判断
        if any(word in text_lower for word in ["紧急", "立即", "马上", "丢失", "无法开机"]):
            urgency = "高"
            priority = max(priority, 4)
        elif any(word in text_lower for word in ["尽快", "着急", "重要"]):
            urgency = "中"
        else:
            urgency = "低"
        
        # 类别判断
        if any(word in text_lower for word in ["手机", "设备", "硬件"]):
            category = "硬件"
        elif any(word in text_lower for word in ["网络", "连接", "WiFi", "信号"]):
            category = "网络"
        elif any(word in text_lower for word in ["服务", "态度", "客服"]):
            category = "服务"
        else:
            category = "其他"
        
        # 关键词提取
        keywords = [word for word in ["手机", "网络", "服务", "问题", "帮助", "设置"] 
                   if word in text_lower]
        
        return UserRequirement(
            requirement_type=requirement_type,
            content=text,
            priority=priority,
            confidence=0.7,
            emotion=emotion,
            urgency=urgency,
            category=category,
            keywords=keywords,
            timestamp=time.time(),
            original_text=text
        )


class VoiceAgent:
    """语音Agent主类"""
    
    def __init__(self, ai_config: AIConfig = None, output_file: str = "voice_agent_output.txt"):
        self.ai_config = ai_config or create_ai_config_from_env()
        self.output_file = output_file
        self.requirement_analyzer = RequirementAnalyzer(self.ai_config)
        self.voice_synthesis = VoiceSynthesisEngine()
        self.recognition_client = VoiceRecognitionClient()
        self.session_requirements: Dict[str, List[UserRequirement]] = {}
        
    async def process_voice_input(self, voice_input: VoiceInput) -> VoiceOutput:
        """处理语音输入"""
        try:
            # 语音识别
            recognition_result = await self.recognition_client.recognize(
                voice_input.audio_data, 
                voice_input.audio_config
            )
            
            if not recognition_result.text:
                logger.warning("语音识别失败，无法获取文本内容")
                return VoiceOutput(
                    session_id=voice_input.session_id or "unknown",
                    requirements=[],
                    summary="语音识别失败",
                    recommendations=["请重新说话或检查音频质量"],
                    next_actions=["重新录音"]
                )
            
            # 需求分析
            requirement = await self.requirement_analyzer.analyze_requirement(recognition_result.text)
            
            # 保存会话历史
            session_id = voice_input.session_id or f"session_{int(time.time())}"
            if session_id not in self.session_requirements:
                self.session_requirements[session_id] = []
            self.session_requirements[session_id].append(requirement)
            
            # 生成建议和行动
            recommendations = self._generate_recommendations(requirement)
            next_actions = self._generate_next_actions(requirement)
            summary = self._generate_summary(requirement)
            
            # 创建输出结果
            output = VoiceOutput(
                session_id=session_id,
                requirements=[requirement],
                summary=summary,
                recommendations=recommendations,
                next_actions=next_actions
            )
            
            # 保存输出
            self._save_output(output)
            
            return output
            
        except Exception as e:
            logger.error(f"处理语音输入异常: {e}")
            return VoiceOutput(
                session_id=voice_input.session_id or "error",
                requirements=[],
                summary="处理失败",
                recommendations=["请检查网络连接或稍后重试"],
                next_actions=["重新尝试"]
            )
    
    def _generate_recommendations(self, requirement: UserRequirement) -> List[str]:
        """生成建议"""
        recommendations = []
        
        if requirement.requirement_type == "投诉":
            recommendations.extend([
                "我们会立即调查此事",
                "将安排专人跟进处理",
                "请提供更多详细信息"
            ])
        elif requirement.requirement_type == "技术支持":
            recommendations.extend([
                "请尝试重启设备",
                "检查网络连接状态",
                "联系技术支持热线"
            ])
        elif requirement.requirement_type == "咨询":
            recommendations.extend([
                "请查看用户手册",
                "访问我们的帮助中心",
                "观看相关教程视频"
            ])
        else:
            recommendations.append("感谢您的反馈，我们会继续改进服务")
        
        return recommendations
    
    def _generate_next_actions(self, requirement: UserRequirement) -> List[str]:
        """生成下一步行动"""
        actions = []
        
        if requirement.urgency == "高":
            actions.append("立即处理")
        elif requirement.urgency == "中":
            actions.append("优先处理")
        else:
            actions.append("正常处理")
        
        if requirement.requirement_type == "投诉":
            actions.extend(["记录投诉信息", "转交相关部门"])
        elif requirement.requirement_type == "技术支持":
            actions.extend(["创建工单", "分配技术支持"])
        else:
            actions.append("记录用户反馈")
        
        return actions
    
    def _generate_summary(self, requirement: UserRequirement) -> str:
        """生成需求总结"""
        return f"用户{requirement.requirement_type}：{requirement.content}，优先级{requirement.priority}，紧急程度{requirement.urgency}"
    
    def _save_output(self, output: VoiceOutput):
        """保存输出结果"""
        try:
            output_data = asdict(output)
            output_data["timestamp"] = datetime.fromtimestamp(output.timestamp).isoformat()
            
            with open(self.output_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(output_data, ensure_ascii=False, indent=2) + '\n')
                
        except Exception as e:
            logger.error(f"保存输出失败: {e}")
    
    async def process_text_input(self, text: str, session_id: str = None) -> VoiceOutput:
        """处理文本输入（用于测试和调试）"""
        # 创建模拟的语音输入
        voice_input = VoiceInput(
            audio_data=b"simulated",
            audio_config=None,
            input_type=None,
            session_id=session_id,
            timestamp=time.time()
        )
        
        # 直接分析文本
        requirement = await self.requirement_analyzer.analyze_requirement(text)
        requirement.original_text = text
        
        # 保存会话历史
        if session_id not in self.session_requirements:
            self.session_requirements[session_id] = []
        self.session_requirements[session_id].append(requirement)
        
        # 生成输出
        recommendations = self._generate_recommendations(requirement)
        next_actions = self._generate_next_actions(requirement)
        summary = self._generate_summary(requirement)
        
        output = VoiceOutput(
            session_id=session_id or f"text_session_{int(time.time())}",
            requirements=[requirement],
            summary=summary,
            recommendations=recommendations,
            next_actions=next_actions
        )
        
        self._save_output(output)
        return output


async def create_voice_agent(ai_config: AIConfig = None, output_file: str = "voice_agent_output.txt") -> VoiceAgent:
    """创建语音Agent实例"""
    return VoiceAgent(ai_config=ai_config, output_file=output_file)


async def process_voice_file(audio_file_path: str, ai_config: AIConfig = None) -> VoiceOutput:
    """处理语音文件"""
    # 这里应该实现从文件读取音频数据的功能
    # 目前只是模拟实现
    agent = await create_voice_agent(ai_config=ai_config)
    
    # 模拟音频数据
    with open(audio_file_path, 'rb') as f:
        audio_data = f.read()
    
    voice_input = VoiceInput(
        audio_data=audio_data,
        audio_config=None,
        input_type=None,
        session_id=f"file_{Path(audio_file_path).stem}",
        timestamp=time.time()
    )
    
    return await agent.process_voice_input(voice_input) 