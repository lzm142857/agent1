"""
Agent主程序
负责处理analysis中的分析结果，分析用户需求，记录用户信息，并输出结果
"""

import asyncio
import json
import time
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from collections import deque
from analysis import AdvancedStreamAnalyzer, create_ai_client, AIConfig, create_ai_config_from_env, StreamConfig, AIRequest
from stream_ai_analyzer import AnalysisResult, AnalysisType
from thinking_modes import ThinkingManager, ThinkingConfig, ThinkingMode, ThinkingRequest, ThinkingResult
from models import UserRequirement, UserInformation, AgentOutput

logger = logging.getLogger(__name__)


@dataclass
class QueueItem:
    """队列项"""
    user_id: str
    session_id: str
    analysis_results: List[AnalysisResult]
    priority: int = 3
    timestamp: float = None
    callback: Optional[Callable] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()


class QueueManager:
    """队列管理器"""
    
    def __init__(self, max_size: int = 1000):
        self.queue = deque(maxlen=max_size)
        self.processing = False
        self.processing_task = None
        self.lock = asyncio.Lock()
        
    async def add_to_queue(self, item: QueueItem) -> bool:
        """添加项目到队列"""
        async with self.lock:
            if len(self.queue) >= self.queue.maxlen:
                logger.warning("队列已满，无法添加新项目")
                return False
            
            self.queue.append(item)
            logger.info(f"添加项目到队列: {item.user_id} - {item.session_id}, 优先级: {item.priority}")
            return True
    
    async def get_next_item(self) -> Optional[QueueItem]:
        """获取下一个要处理的项目（按优先级排序）"""
        async with self.lock:
            if not self.queue:
                return None
            
            # 按优先级排序，优先级高的先处理
            items = list(self.queue)
            items.sort(key=lambda x: (-x.priority, x.timestamp))
            
            # 移除并返回优先级最高的项目
            next_item = items[0]
            self.queue.remove(next_item)
            return next_item
    
    async def start_processing(self, processor_func: Callable):
        """开始处理队列"""
        if self.processing:
            logger.warning("队列处理器已在运行")
            return
        
        self.processing = True
        self.processing_task = asyncio.create_task(self._process_queue(processor_func))
        logger.info("队列处理器已启动")
    
    async def stop_processing(self):
        """停止处理队列"""
        self.processing = False
        if self.processing_task:
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass
        logger.info("队列处理器已停止")
    
    async def _process_queue(self, processor_func: Callable):
        """队列处理循环"""
        while self.processing:
            try:
                # 获取下一个项目
                item = await self.get_next_item()
                if item is None:
                    # 队列为空，等待一段时间
                    await asyncio.sleep(1)
                    continue
                
                logger.info(f"开始处理队列项目: {item.user_id} - {item.session_id}")
                
                # 处理项目
                try:
                    result = await processor_func(item)
                    
                    # 如果有回调函数，执行回调
                    if item.callback:
                        await item.callback(result)
                        
                    logger.info(f"队列项目处理完成: {item.user_id} - {item.session_id}")
                    
                except Exception as e:
                    logger.error(f"处理队列项目失败: {item.user_id} - {item.session_id}, 错误: {e}")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"队列处理循环错误: {e}")
                await asyncio.sleep(1)
    
    def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态"""
        return {
            "queue_size": len(self.queue),
            "max_size": self.queue.maxlen,
            "processing": self.processing
        }


class AgentMain:
    """Agent主程序"""
    
    def __init__(self, output_file: str = "phone_agent_output.txt", enable_queue: bool = True, max_queue_size: int = 1000, thinking_config: ThinkingConfig = None, ai_config: AIConfig = None):
        self.output_file = Path(output_file)
        self.user_sessions: Dict[str, UserInformation] = {}
        self.analysis_results: List[AnalysisResult] = []
        self.requirements_history: List[UserRequirement] = []
        
        # 初始化AI配置和客户端
        self.ai_config = ai_config or create_ai_config_from_env()
        self.ai_client = create_ai_client(self.ai_config)
        self.analyzer = AdvancedStreamAnalyzer(ai_config=self.ai_config)
        
        # 队列支持
        self.enable_queue = enable_queue
        if self.enable_queue:
            self.queue_manager = QueueManager(max_queue_size)
            self.queue_processing_results: Dict[str, AgentOutput] = {}
        
        # 思考模式支持
        self.thinking_config = thinking_config or ThinkingConfig()
        self.thinking_manager = ThinkingManager(self.thinking_config)
        
        # 需求类型映射
        self.requirement_types = {
            "查询": ["查询", "搜索", "找", "了解", "知道", "什么", "如何", "为什么"],
            "操作": ["执行", "运行", "启动", "停止", "打开", "关闭", "设置", "配置"],
            "建议": ["建议", "推荐", "应该", "最好", "可以", "建议"],
            "帮助": ["帮助", "求助", "支持", "问题", "错误", "故障"],
            "反馈": ["反馈", "评价", "意见", "建议", "改进"]
        }
        
    async def process_analysis_result(self, analysis_result: AnalysisResult) -> Optional[UserRequirement]:
        """处理分析结果，识别用户需求"""
        if not analysis_result or not analysis_result.content.strip():
            return None
            
        content = analysis_result.content
        
        # 使用AI分析用户需求
        requirement = await self._analyze_user_requirement(content, analysis_result)
        
        if requirement:
            self.requirements_history.append(requirement)
            logger.info(f"识别到用户需求: {requirement.requirement_type} - {requirement.content}")
            
        return requirement
    
    async def _analyze_user_requirement(self, content: str, analysis_result: AnalysisResult) -> Optional[UserRequirement]:
        """使用AI分析用户需求"""
        # 构建分析提示
        prompt = f"""
        请分析以下用户输入，识别用户的需求类型和内容：
        
        用户输入：{content}
        AI分析结果：{analysis_result.metadata.get('ai_response', '')}
        
        请返回JSON格式的结果：
        {{
            "requirement_type": "需求类型（查询/操作/建议/帮助/反馈）",
            "content": "需求内容摘要",
            "priority": "优先级（1-5）",
            "confidence": "置信度（0-1）"
        }}
        """
        
        # 创建AI请求
        request = AIRequest(
            prompt=prompt,
            config=StreamConfig(max_tokens=300, temperature=0.3)
        )
        
        # 获取AI响应
        response_content = ""
        async for response in self.ai_client.stream_completion(request):
            response_content += response.content
            
        try:
            # 解析AI响应
            if response_content.strip():
                # 尝试提取JSON部分
                json_start = response_content.find('{')
                json_end = response_content.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = response_content[json_start:json_end]
                    result = json.loads(json_str)
                    
                    return UserRequirement(
                        requirement_type=result.get('requirement_type', '未知'),
                        content=result.get('content', content),
                        priority=int(result.get('priority', 3)),
                        confidence=float(result.get('confidence', 0.5)),
                        timestamp=time.time()
                    )
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"解析AI响应失败: {e}")
            
        # 如果AI分析失败，使用规则匹配
        return self._rule_based_requirement_analysis(content)
    
    def _rule_based_requirement_analysis(self, content: str) -> Optional[UserRequirement]:
        """基于规则的需求分析"""
        content_lower = content.lower()
        
        # 匹配需求类型
        matched_type = "未知"
        for req_type, keywords in self.requirement_types.items():
            if any(keyword in content_lower for keyword in keywords):
                matched_type = req_type
                break
                
        # 计算优先级（基于关键词密度）
        priority = 3
        if any(word in content_lower for word in ["紧急", "立即", "马上", "快"]):
            priority = 5
        elif any(word in content_lower for word in ["重要", "关键", "主要"]):
            priority = 4
        elif any(word in content_lower for word in ["一般", "普通"]):
            priority = 2
        elif any(word in content_lower for word in ["随便", "无所谓"]):
            priority = 1
            
        return UserRequirement(
            requirement_type=matched_type,
            content=content,
            priority=priority,
            confidence=0.6,
            timestamp=time.time()
        )
    
    def update_user_information(self, user_id: str, session_id: str, 
                               content: str, requirement: UserRequirement = None):
        """更新用户信息"""
        if session_id not in self.user_sessions:
            # 创建新的用户会话
            self.user_sessions[session_id] = UserInformation(
                user_id=user_id,
                session_id=session_id,
                input_history=[],
                requirements=[],
                preferences={},
                created_at=time.time(),
                updated_at=time.time()
            )
        
        user_info = self.user_sessions[session_id]
        user_info.input_history.append(content)
        user_info.updated_at = time.time()
        
        if requirement:
            user_info.requirements.append(requirement)
            
        logger.info(f"更新用户信息: {user_id} - {session_id}")
    
    def generate_recommendations(self, user_info: UserInformation) -> List[str]:
        """生成推荐建议"""
        recommendations = []
        
        # 基于用户历史生成推荐
        if len(user_info.requirements) > 0:
            recent_requirements = user_info.requirements[-3:]  # 最近3个需求
            
            # 分析需求模式
            requirement_types = [req.requirement_type for req in recent_requirements]
            if requirement_types.count("查询") >= 2:
                recommendations.append("您似乎经常进行查询操作，建议使用更精确的关键词来提高搜索效率")
            
            if requirement_types.count("操作") >= 2:
                recommendations.append("您进行了多个操作，建议在执行前确认操作的正确性")
                
        # 基于输入历史生成推荐
        if len(user_info.input_history) > 5:
            recommendations.append("您已经进行了多次交互，建议保存重要的操作结果")
            
        # 通用推荐
        recommendations.append("如需帮助，请随时询问")
        
        return recommendations
    
    def generate_actions_summary(self, requirements: List[UserRequirement]) -> List[str]:
        """生成操作摘要"""
        actions = []
        
        for req in requirements:
            if req.requirement_type == "操作":
                actions.append(f"执行了操作: {req.content}")
            elif req.requirement_type == "查询":
                actions.append(f"进行了查询: {req.content}")
            elif req.requirement_type == "建议":
                actions.append(f"提供了建议: {req.content}")
                
        return actions
    
    async def process_session(self, user_id: str, session_id: str, 
                            analysis_results: List[AnalysisResult]) -> AgentOutput:
        """处理整个会话"""
        logger.info(f"开始处理会话: {session_id}")
        
        # 处理所有分析结果
        session_requirements = []
        all_thinking_results = []
        
        for result in analysis_results:
            # 同时进行快速和深度思考
            fast_request = ThinkingRequest(
                user_id=user_id,
                session_id=session_id,
                content=result.content,
                mode=ThinkingMode.FAST,
                priority=3,
                metadata={"analysis_result": result.metadata}
            )
            
            deep_request = ThinkingRequest(
                user_id=user_id,
                session_id=session_id,
                content=result.content,
                mode=ThinkingMode.DEEP,
                priority=3,
                metadata={"analysis_result": result.metadata}
            )
            
            # 并发执行快速和深度思考
            fast_result, deep_result = await asyncio.gather(
                self.thinking_manager.think(fast_request),
                self.thinking_manager.think(deep_request)
            )
            
            all_thinking_results.extend([fast_result, deep_result])
            
            # 基于深度思考结果处理需求
            requirement = await self.process_analysis_result(result)
            if requirement:
                session_requirements.append(requirement)
                self.update_user_information(user_id, session_id, result.content, requirement)
            else:
                self.update_user_information(user_id, session_id, result.content)
        
        # 获取用户信息
        user_info = self.user_sessions.get(session_id)
        if not user_info:
            user_info = UserInformation(
                user_id=user_id,
                session_id=session_id,
                input_history=[],
                requirements=session_requirements,
                preferences={},
                created_at=time.time(),
                updated_at=time.time()
            )
            self.user_sessions[session_id] = user_info
        
        # 生成推荐和操作摘要
        recommendations = self.generate_recommendations(user_info)
        actions_taken = self.generate_actions_summary(session_requirements)
        
        # 生成文本和语音输出
        text_output, voice_output = self._generate_outputs(all_thinking_results)
        
        # 添加思考结果到推荐中
        for thinking_result in all_thinking_results:
            if thinking_result.mode == ThinkingMode.DEEP:
                recommendations.append(f"深度思考建议: {thinking_result.content}")
            else:
                recommendations.append(f"快速响应: {thinking_result.content}")
        
        # 创建输出结果
        output = AgentOutput(
            session_id=session_id,
            user_id=user_id,
            analysis_results=analysis_results,
            identified_requirements=session_requirements,
            user_information=user_info,
            recommendations=recommendations,
            actions_taken=actions_taken,
            thinking_results=all_thinking_results,
            text_output=text_output,
            voice_output=voice_output
        )
        
        return output
    
    async def start_queue_processing(self):
        """启动队列处理"""
        if not self.enable_queue:
            logger.warning("队列功能未启用")
            return
        
        await self.queue_manager.start_processing(self._process_queue_item)
        logger.info("Agent队列处理已启动")
    
    async def stop_queue_processing(self):
        """停止队列处理"""
        if not self.enable_queue:
            return
        
        await self.queue_manager.stop_processing()
        logger.info("Agent队列处理已停止")
    
    async def add_to_processing_queue(self, user_id: str, session_id: str, 
                                    analysis_results: List[AnalysisResult], 
                                    priority: int = 3, 
                                    callback: Optional[Callable] = None) -> bool:
        """添加处理任务到队列"""
        if not self.enable_queue:
            logger.warning("队列功能未启用，直接处理")
            output = await self.process_session(user_id, session_id, analysis_results)
            if callback:
                await callback(output)
            return True
        
        # 创建队列项
        queue_item = QueueItem(
            user_id=user_id,
            session_id=session_id,
            analysis_results=analysis_results,
            priority=priority,
            callback=callback
        )
        
        # 添加到队列
        success = await self.queue_manager.add_to_queue(queue_item)
        if success:
            logger.info(f"任务已添加到队列: {user_id} - {session_id}")
        else:
            logger.error(f"添加任务到队列失败: {user_id} - {session_id}")
        
        return success
    
    async def _process_queue_item(self, item: QueueItem) -> AgentOutput:
        """处理队列中的单个项目"""
        logger.info(f"开始处理队列项目: {item.user_id} - {item.session_id}")
        
        # 处理会话
        output = await self.process_session(
            item.user_id, 
            item.session_id, 
            item.analysis_results
        )
        
        # 保存结果
        self.queue_processing_results[item.session_id] = output
        self.save_output(output)
        
        logger.info(f"队列项目处理完成: {item.user_id} - {item.session_id}")
        return output
    
    def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态"""
        if not self.enable_queue:
            return {"enabled": False}
        
        status = self.queue_manager.get_queue_status()
        status["enabled"] = True
        status["processing_results_count"] = len(self.queue_processing_results)
        return status
    
    def get_processing_result(self, session_id: str) -> Optional[AgentOutput]:
        """获取处理结果"""
        if not self.enable_queue:
            return None
        
        return self.queue_processing_results.get(session_id)
    
    def get_thinking_stats(self) -> Dict[str, Any]:
        """获取思考模式统计信息"""
        return self.thinking_manager.get_stats()
    
    async def clear_thinking_cache(self):
        """清空思考缓存"""
        await self.thinking_manager.clear_cache()
    
    async def quick_think(self, content: str, user_id: str = "default", session_id: str = None) -> ThinkingResult:
        """快速思考 - 使用thinking_modes模块"""
        from thinking_modes import quick_think
        return await quick_think(content, user_id, session_id, self.ai_config)
    
    async def deep_think(self, content: str, user_id: str = "default", session_id: str = None) -> ThinkingResult:
        """深度思考 - 使用thinking_modes模块"""
        from thinking_modes import deep_think
        return await deep_think(content, user_id, session_id, self.ai_config)
    
    async def auto_think(self, content: str, user_id: str = "default", session_id: str = None) -> ThinkingResult:
        """自动思考 - 使用thinking_modes模块"""
        from thinking_modes import auto_think
        return await auto_think(content, user_id, session_id, self.ai_config)
    
    def _generate_outputs(self, thinking_results: List[ThinkingResult]) -> tuple[str, str]:
        """根据思考结果生成文本和语音输出
        
        Args:
            thinking_results: 思考结果列表
            
        Returns:
            tuple: (text_output, voice_output)
        """
        # 分离快速和深度思考结果
        fast_results = [r for r in thinking_results if r.mode == ThinkingMode.FAST]
        deep_results = [r for r in thinking_results if r.mode == ThinkingMode.DEEP]
        
        # 计算平均处理时间
        fast_avg_time = sum(r.processing_time for r in fast_results) / len(fast_results) if fast_results else 0
        deep_avg_time = sum(r.processing_time for r in deep_results) / len(deep_results) if deep_results else 0
        
        # 计算速度差异
        speed_difference = abs(deep_avg_time - fast_avg_time)
        speed_threshold = 2.0  # 速度差异阈值（秒）
        
        # 生成文本输出（始终包含深度思考结果）
        text_parts = []
        for deep_result in deep_results:
            text_parts.append(f"深度分析: {deep_result.content}")
        
        # 如果没有深度思考结果，使用快速思考结果
        if not text_parts and fast_results:
            for fast_result in fast_results:
                text_parts.append(f"快速响应: {fast_result.content}")
        
        text_output = "\n".join(text_parts) if text_parts else "暂无分析结果"
        
        # 根据速度差异决定语音输出
        if speed_difference <= speed_threshold:
            # 速度差异小，语音输出深度思考内容
            voice_parts = []
            for deep_result in deep_results:
                voice_parts.append(deep_result.content)
            voice_output = " ".join(voice_parts) if voice_parts else "暂无语音输出"
        else:
            # 速度差异大，语音输出快速思考内容
            voice_parts = []
            for fast_result in fast_results:
                voice_parts.append(fast_result.content)
            voice_output = " ".join(voice_parts) if voice_parts else "暂无语音输出"
        
        logger.info(f"输出策略 - 速度差异: {speed_difference:.2f}s, 阈值: {speed_threshold}s")
        logger.info(f"文本输出: {len(text_output)} 字符")
        logger.info(f"语音输出: {len(voice_output)} 字符")
        
        return text_output, voice_output
    
    def save_output(self, output: AgentOutput):
        """保存输出结果到文件"""
        try:
            # 准备输出内容
            output_content = self._format_output(output)
            
            # 写入文件
            with open(self.output_file, 'w', encoding='utf-8') as f:
                f.write(output_content)
                
            logger.info(f"输出结果已保存到: {self.output_file}")
            
        except Exception as e:
            logger.error(f"保存输出失败: {e}")
    
    def _format_output(self, output: AgentOutput) -> str:
        """格式化输出内容"""
        lines = []
        lines.append("=" * 60)
        lines.append("PHONE AGENT 输出报告")
        lines.append("=" * 60)
        lines.append(f"生成时间: {datetime.fromtimestamp(output.timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"会话ID: {output.session_id}")
        lines.append(f"用户ID: {output.user_id}")
        lines.append("")
        
        # 分析结果摘要
        lines.append("📊 分析结果摘要")
        lines.append("-" * 30)
        lines.append(f"总分析结果数: {len(output.analysis_results)}")
        for i, result in enumerate(output.analysis_results, 1):
            lines.append(f"  {i}. 内容: {result.content[:50]}...")
            lines.append(f"     类型: {result.analysis_type.value}")
            lines.append(f"     置信度: {result.confidence:.2f}")
        lines.append("")
        
        # 识别的需求
        lines.append("🎯 识别的用户需求")
        lines.append("-" * 30)
        for i, req in enumerate(output.identified_requirements, 1):
            lines.append(f"  {i}. 类型: {req.requirement_type}")
            lines.append(f"     内容: {req.content}")
            lines.append(f"     优先级: {req.priority}/5")
            lines.append(f"     置信度: {req.confidence:.2f}")
        lines.append("")
        
        # 用户信息
        lines.append("👤 用户信息")
        lines.append("-" * 30)
        lines.append(f"输入历史数量: {len(output.user_information.input_history)}")
        lines.append(f"需求历史数量: {len(output.user_information.requirements)}")
        lines.append(f"会话创建时间: {datetime.fromtimestamp(output.user_information.created_at).strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"最后更新时间: {datetime.fromtimestamp(output.user_information.updated_at).strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")
        
        # 推荐建议
        lines.append("💡 推荐建议")
        lines.append("-" * 30)
        for i, rec in enumerate(output.recommendations, 1):
            lines.append(f"  {i}. {rec}")
        lines.append("")
        
        # 执行的操作
        lines.append("⚡ 执行的操作")
        lines.append("-" * 30)
        for i, action in enumerate(output.actions_taken, 1):
            lines.append(f"  {i}. {action}")
        if not output.actions_taken:
            lines.append("  暂无操作记录")
        lines.append("")
        
        # 思考结果
        lines.append("🧠 思考结果")
        lines.append("-" * 30)
        if output.thinking_results:
            fast_results = [r for r in output.thinking_results if r.mode == ThinkingMode.FAST]
            deep_results = [r for r in output.thinking_results if r.mode == ThinkingMode.DEEP]
            
            lines.append(f"快速思考结果数: {len(fast_results)}")
            for i, result in enumerate(fast_results, 1):
                lines.append(f"  {i}. 处理时间: {result.processing_time:.3f}s")
                lines.append(f"     置信度: {result.confidence:.2f}")
                lines.append(f"     内容: {result.content[:100]}...")
            
            lines.append(f"深度思考结果数: {len(deep_results)}")
            for i, result in enumerate(deep_results, 1):
                lines.append(f"  {i}. 处理时间: {result.processing_time:.3f}s")
                lines.append(f"     置信度: {result.confidence:.2f}")
                lines.append(f"     内容: {result.content[:100]}...")
        else:
            lines.append("  暂无思考结果")
        lines.append("")
        
        # 输出内容
        lines.append("📤 输出内容")
        lines.append("-" * 30)
        lines.append("📝 文本输出:")
        lines.append(output.text_output if output.text_output else "  暂无文本输出")
        lines.append("")
        lines.append("🔊 语音输出:")
        lines.append(output.voice_output if output.voice_output else "  暂无语音输出")
        lines.append("")
        
        # 详细数据（JSON格式）
        lines.append("📋 详细数据")
        lines.append("-" * 30)
        lines.append(json.dumps(asdict(output), ensure_ascii=False, indent=2))
        
        return "\n".join(lines)
    



# 便捷函数
async def create_agent_main(enable_queue: bool = True, max_queue_size: int = 1000, thinking_config: ThinkingConfig = None, ai_config: AIConfig = None) -> AgentMain:
    """创建Agent主程序实例"""
    return AgentMain(enable_queue=enable_queue, max_queue_size=max_queue_size, thinking_config=thinking_config, ai_config=ai_config)


async def process_analysis_results(analysis_results: List[AnalysisResult], 
                                 user_id: str = "default_user",
                                 session_id: str = None,
                                 use_queue: bool = True,
                                 priority: int = 3) -> AgentOutput:
    """处理分析结果的便捷函数"""
    if session_id is None:
        session_id = f"session_{int(time.time())}"
        
    agent = await create_agent_main(enable_queue=use_queue)
    
    if use_queue:
        # 使用队列处理
        await agent.start_queue_processing()
        success = await agent.add_to_processing_queue(
            user_id, session_id, analysis_results, priority
        )
        if not success:
            logger.error("添加任务到队列失败")
            return None
        
        # 等待处理完成
        while True:
            result = agent.get_processing_result(session_id)
            if result:
                await agent.stop_queue_processing()
                return result
            await asyncio.sleep(0.1)
    else:
        # 直接处理
        output = await agent.process_session(user_id, session_id, analysis_results)
        agent.save_output(output)
        return output


async def add_to_processing_queue(analysis_results: List[AnalysisResult],
                                user_id: str = "default_user",
                                session_id: str = None,
                                priority: int = 3,
                                callback: Optional[Callable] = None) -> bool:
    """添加分析结果到处理队列的便捷函数"""
    if session_id is None:
        session_id = f"session_{int(time.time())}"
    
    agent = await create_agent_main(enable_queue=True)
    await agent.start_queue_processing()
    
    return await agent.add_to_processing_queue(
        user_id, session_id, analysis_results, priority, callback
    )


 