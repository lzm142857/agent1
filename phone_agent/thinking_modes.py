"""
思考模式模块
实现快慢思考功能，支持快速响应和深度分析
"""

import asyncio
import time
import logging
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from concurrent.futures import ThreadPoolExecutor
from stream_ai_analyzer import AnalysisResult, AnalysisType

# 导入AI配置相关类（延迟导入以避免循环依赖）
# from analysis import AIConfig, AIProvider, create_ai_client, AIRequest, AIResponse, StreamConfig

logger = logging.getLogger(__name__)


class ThinkingMode(Enum):
    """思考模式"""
    FAST = "fast"      # 快速思考
    DEEP = "deep"      # 深度思考
    AUTO = "auto"      # 自动选择


@dataclass
class ThinkingConfig:
    """思考配置"""
    mode: ThinkingMode = ThinkingMode.AUTO
    fast_threshold: float = 0.5  # 快速思考阈值（秒）
    deep_timeout: float = 30.0   # 深度思考超时时间（秒）
    max_concurrent_deep: int = 3  # 最大并发深度思考数
    enable_caching: bool = True   # 是否启用缓存
    cache_ttl: float = 300.0      # 缓存生存时间（秒）
    # AI配置
    ai_config: "AIConfig" = None
    # GPT-4模型配置
    gpt4_fast_model: str = "gpt-4"  # GPT-4快思考模型
    gpt4_deep_model: str = "gpt-4"  # GPT-4慢思考模型


@dataclass
class ThinkingResult:
    """思考结果"""
    mode: ThinkingMode
    content: str
    confidence: float
    processing_time: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    is_cached: bool = False


@dataclass
class ThinkingRequest:
    """思考请求"""
    user_id: str
    session_id: str
    content: str
    mode: ThinkingMode = ThinkingMode.AUTO
    priority: int = 3
    callback: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class ThinkingCache:
    """思考缓存"""
    
    def __init__(self, ttl: float = 300.0):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.ttl = ttl
    
    def _generate_key(self, content: str, mode: ThinkingMode) -> str:
        """生成缓存键"""
        return f"{mode.value}:{hash(content)}"
    
    def get(self, content: str, mode: ThinkingMode) -> Optional[ThinkingResult]:
        """获取缓存结果"""
        key = self._generate_key(content, mode)
        if key in self.cache:
            cached_data = self.cache[key]
            if time.time() - cached_data["timestamp"] < self.ttl:
                return ThinkingResult(
                    mode=cached_data["mode"],
                    content=cached_data["content"],
                    confidence=cached_data["confidence"],
                    processing_time=cached_data["processing_time"],
                    metadata=cached_data["metadata"],
                    timestamp=cached_data["timestamp"],
                    is_cached=True
                )
            else:
                # 过期，删除缓存
                del self.cache[key]
        return None
    
    def set(self, content: str, result: ThinkingResult):
        """设置缓存结果"""
        key = self._generate_key(content, result.mode)
        self.cache[key] = {
            "mode": result.mode,
            "content": result.content,
            "confidence": result.confidence,
            "processing_time": result.processing_time,
            "metadata": result.metadata,
            "timestamp": result.timestamp
        }
    
    def clear(self):
        """清空缓存"""
        self.cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return {
            "cache_size": len(self.cache),
            "ttl": self.ttl
        } 


class FastThinkingEngine:
    """快速思考引擎 - 使用GPT-4快思考模型"""
    
    def __init__(self, ai_config: "AIConfig" = None, model: str = "gpt-4"):
        if ai_config is None:
            from analysis import AIConfig
            self.ai_config = AIConfig()
        else:
            self.ai_config = ai_config
        self.model = model
        self.ai_client = None
        self._init_ai_client()
    
    def _init_ai_client(self):
        """初始化AI客户端"""
        try:
            # 延迟导入以避免循环依赖
            from analysis import AIProvider, create_ai_client
            
            # 优先使用GPT-4快思考模型
            if self.ai_config and self.ai_config.is_provider_configured(AIProvider.OPENAI):
                self.ai_client = create_ai_client(self.ai_config, AIProvider.OPENAI, "fast")
                logger.info(f"快速思考引擎初始化成功，使用GPT-4快思考模型: {self.model}")
            else:
                self.ai_client = create_ai_client(self.ai_config)
                logger.info(f"快速思考引擎初始化成功，使用模型: {self.model}")
        except Exception as e:
            logger.error(f"快速思考引擎初始化失败: {e}")
            self.ai_client = None
    
    async def think(self, content: str, metadata: Dict[str, Any] = None) -> ThinkingResult:
        """快速思考 - 使用GPT-4快思考模型"""
        start_time = time.time()
        
        try:
            if self.ai_client is None:
                # 如果AI客户端未初始化，使用备用方案
                response = await self._fallback_fast_think(content)
            else:
                # 使用GPT-4快思考模型
                response = await self._call_gpt4_fast_model(content, metadata)
            
            processing_time = time.time() - start_time
            
            return ThinkingResult(
                mode=ThinkingMode.FAST,
                content=response,
                confidence=0.8,  # 快速思考置信度
                processing_time=processing_time,
                metadata={
                    "method": "gpt4_fast_model",
                    "model": self.model,
                    "original_content": content,
                    **(metadata or {})
                }
            )
        except Exception as e:
            logger.error(f"快速思考出错: {e}")
            # 出错时使用备用方案
            processing_time = time.time() - start_time
            fallback_response = await self._fallback_fast_think(content)
            
            return ThinkingResult(
                mode=ThinkingMode.FAST,
                content=fallback_response,
                confidence=0.5,  # 备用方案置信度较低
                processing_time=processing_time,
                metadata={
                    "method": "fallback",
                    "error": str(e),
                    "original_content": content,
                    **(metadata or {})
                }
            )
    
    async def _call_gpt4_fast_model(self, content: str, metadata: Dict[str, Any] = None) -> str:
        """调用GPT-4快思考模型"""
        # 延迟导入以避免循环依赖
        from analysis import AIProvider
        
        # 获取正确的模型名称
        model_name = self.model
        if self.ai_config and self.ai_config.is_provider_configured(AIProvider.OPENAI):
            model_name = self.ai_config.openai_model
        
        # 构建快速思考的提示词
        prompt = f"""请进行快速思考并给出简洁的回答。

用户输入: {content}

要求:
1. 快速理解用户意图
2. 给出简洁、直接的回答
3. 如果是简单问题，直接回答
4. 如果是复杂问题，给出快速建议
5. 保持友好和专业的语气

请回答:"""
        
        # 延迟导入以避免循环依赖
        from analysis import StreamConfig, AIRequest
        
        # 创建AI请求
        stream_config = StreamConfig(
            max_tokens=200,  # 快速思考限制token数量
            temperature=0.7,
            stream=False  # 快速思考不需要流式
        )
        
        request = AIRequest(
            prompt=prompt,
            config=stream_config,
            context=metadata or {}
        )
        
        # 调用AI模型
        response_content = ""
        async for response in self.ai_client.stream_completion(request):
            response_content += response.content
        
        return response_content.strip() if response_content else "我正在快速思考中，请稍等..."
    
    async def _fallback_fast_think(self, content: str) -> str:
        """备用快速思考方案"""
        # 智能模式匹配作为备用
        content_lower = content.lower()
        
        # 问候类
        if any(word in content_lower for word in ["你好", "hi", "hello", "早上好", "下午好", "晚上好"]):
            return "你好！我是Phone Agent，有什么可以帮助你的吗？"
        
        # 感谢类
        elif any(word in content_lower for word in ["谢谢", "感谢", "thank", "thanks"]):
            return "不客气！很高兴能帮到你！如果还有其他问题，随时告诉我。"
        
        # 问题类
        elif "?" in content or "？" in content:
            if any(word in content_lower for word in ["天气", "weather"]):
                return "关于天气查询，我建议你查看当地的天气预报应用或网站获取最新信息。"
            elif any(word in content_lower for word in ["时间", "几点", "time"]):
                return f"当前时间是 {time.strftime('%H:%M:%S')}，日期是 {time.strftime('%Y年%m月%d日')}。"
            elif any(word in content_lower for word in ["帮助", "help", "怎么", "如何"]):
                return "我可以帮助你处理各种问题。请告诉我具体需要什么帮助，我会尽力为你提供支持。"
            else:
                return "这是一个很好的问题。由于网络连接问题，我暂时无法访问AI服务，但我可以为你提供基本的帮助和建议。"
        
        # 短文本
        elif len(content) < 10:
            return "请提供更多详细信息，这样我才能更好地帮助你解决问题。"
        
        # 包含特定关键词
        elif any(word in content_lower for word in ["天气", "weather"]):
            return "关于天气信息，建议查看专业的天气预报服务获取准确数据。"
        elif any(word in content_lower for word in ["新闻", "news"]):
            return "对于新闻资讯，建议访问权威的新闻网站获取最新信息。"
        elif any(word in content_lower for word in ["翻译", "translate"]):
            return "翻译功能需要网络连接。建议使用在线翻译工具或翻译应用。"
        
        # 默认回复
        else:
            return "我收到了你的信息。由于网络连接问题，我暂时无法提供完整的AI分析，但我可以为你提供基本的帮助和建议。请告诉我具体需要什么帮助。"


class DeepThinkingEngine:
    """深度思考引擎 - 使用GPT-4慢思考模型"""
    
    def __init__(self, ai_config: "AIConfig" = None, model: str = "gpt-4", max_workers: int = 3):
        if ai_config is None:
            from analysis import AIConfig
            self.ai_config = AIConfig()
        else:
            self.ai_config = ai_config
        self.model = model
        self.ai_client = None
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self._init_ai_client()
    
    def _init_ai_client(self):
        """初始化AI客户端"""
        try:
            # 延迟导入以避免循环依赖
            from analysis import AIProvider, create_ai_client
            
            # 优先使用GPT-4慢思考模型
            if self.ai_config and self.ai_config.is_provider_configured(AIProvider.OPENAI):
                self.ai_client = create_ai_client(self.ai_config, AIProvider.OPENAI, "deep")
                logger.info(f"深度思考引擎初始化成功，使用GPT-4慢思考模型: {self.model}")
            else:
                self.ai_client = create_ai_client(self.ai_config)
                logger.info(f"深度思考引擎初始化成功，使用模型: {self.model}")
        except Exception as e:
            logger.error(f"深度思考引擎初始化失败: {e}")
            self.ai_client = None
    
    async def think(self, content: str, metadata: Dict[str, Any] = None) -> ThinkingResult:
        """深度思考 - 使用GPT-4慢思考模型"""
        start_time = time.time()
        
        try:
            if self.ai_client is None:
                # 如果AI客户端未初始化，使用备用方案
                response = await self._fallback_deep_think(content)
            else:
                # 使用GPT-4慢思考模型
                response = await self._call_gpt4_deep_model(content, metadata)
            
            processing_time = time.time() - start_time
            
            return ThinkingResult(
                mode=ThinkingMode.DEEP,
                content=response,
                confidence=0.9,  # 深度思考置信度较高
                processing_time=processing_time,
                metadata={
                    "method": "gpt4_deep_model",
                    "model": self.model,
                    "original_content": content,
                    **(metadata or {})
                }
            )
        except Exception as e:
            logger.error(f"深度思考出错: {e}")
            # 出错时使用备用方案
            processing_time = time.time() - start_time
            fallback_response = await self._fallback_deep_think(content)
            
            return ThinkingResult(
                mode=ThinkingMode.DEEP,
                content=fallback_response,
                confidence=0.6,  # 备用方案置信度较低
                processing_time=processing_time,
                metadata={
                    "method": "fallback",
                    "error": str(e),
                    "original_content": content,
                    **(metadata or {})
                }
            )
    
    async def _call_gpt4_deep_model(self, content: str, metadata: Dict[str, Any] = None) -> str:
        """调用GPT-4慢思考模型"""
        # 延迟导入以避免循环依赖
        from analysis import AIProvider
        
        # 获取正确的模型名称
        model_name = self.model
        if self.ai_config and self.ai_config.is_provider_configured(AIProvider.OPENAI):
            model_name = self.ai_config.openai_model
        
        # 构建深度思考的提示词
        prompt = f"""请进行深度思考并给出全面的分析。

用户输入: {content}

要求:
1. 深入分析用户的需求和意图
2. 考虑多个角度和可能性
3. 提供详细、全面的回答
4. 如果涉及问题解决，提供具体的步骤和建议
5. 如果涉及学习或指导，提供系统的解释
6. 考虑上下文和潜在的影响
7. 保持逻辑清晰，结构合理

请进行深度分析并回答:"""
        
        # 延迟导入以避免循环依赖
        from analysis import StreamConfig, AIRequest
        
        # 创建AI请求
        stream_config = StreamConfig(
            max_tokens=800,  # 深度思考允许更多token
            temperature=0.3,  # 深度思考需要更稳定的输出
            stream=False  # 深度思考不需要流式
        )
        
        request = AIRequest(
            prompt=prompt,
            config=stream_config,
            context=metadata or {}
        )
        
        # 调用AI模型
        response_content = ""
        async for response in self.ai_client.stream_completion(request):
            response_content += response.content
        
        return response_content.strip() if response_content else "我正在深度思考中，请稍等..."
    
    async def _fallback_deep_think(self, content: str) -> str:
        """备用深度思考方案"""
        # 使用原有的分析工具作为备用
        analysis_tasks = []
        for tool_name, tool_func in [
            ("sentiment", self._analyze_sentiment),
            ("intent", self._analyze_intent),
            ("context", self._analyze_context),
            ("recommendation", self._generate_recommendations),
        ]:
            task = asyncio.create_task(tool_func(content, {}))
            analysis_tasks.append((tool_name, task))
        
        # 等待所有分析完成
        results = {}
        for tool_name, task in analysis_tasks:
            try:
                result = await asyncio.wait_for(task, timeout=5.0)
                results[tool_name] = result
            except asyncio.TimeoutError:
                logger.warning(f"深度思考工具 {tool_name} 超时")
                results[tool_name] = {"error": "timeout"}
        
        # 综合所有分析结果
        return await self._synthesize_results(content, results)
    
    async def _analyze_sentiment(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """情感分析"""
        # 模拟情感分析
        positive_words = ["好", "棒", "喜欢", "满意", "开心", "高兴", "优秀", "完美"]
        negative_words = ["坏", "差", "讨厌", "不满", "生气", "失望", "糟糕", "失败"]
        
        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            sentiment = "positive"
            score = min(1.0, positive_count / max(positive_count + negative_count, 1))
        elif negative_count > positive_count:
            sentiment = "negative"
            score = min(1.0, negative_count / max(positive_count + negative_count, 1))
        else:
            sentiment = "neutral"
            score = 0.5
        
        return {
            "sentiment": sentiment,
            "score": score,
            "positive_count": positive_count,
            "negative_count": negative_count
        }
    
    async def _analyze_intent(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """意图分析"""
        intents = {
            "查询": ["查询", "查找", "搜索", "了解", "知道", "什么", "怎么"],
            "操作": ["设置", "打开", "关闭", "启动", "停止", "执行", "运行"],
            "建议": ["建议", "推荐", "意见", "想法", "方案"],
            "问题": ["问题", "错误", "故障", "bug", "异常"],
            "学习": ["学习", "教程", "指导", "教学", "培训"],
        }
        
        content_lower = content.lower()
        detected_intents = []
        
        for intent, keywords in intents.items():
            if any(keyword in content_lower for keyword in keywords):
                detected_intents.append(intent)
        
        return {
            "primary_intent": detected_intents[0] if detected_intents else "general",
            "all_intents": detected_intents,
            "confidence": len(detected_intents) / len(intents) if detected_intents else 0.1
        }
    
    async def _analyze_context(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """上下文分析"""
        # 分析内容长度、复杂度等
        word_count = len(content.split())
        char_count = len(content)
        has_question = "?" in content or "？" in content
        has_emotion = any(emoji in content for emoji in ["😊", "😢", "😡", "😱", "😍"])
        
        complexity = "simple" if word_count < 10 else "medium" if word_count < 30 else "complex"
        
        return {
            "word_count": word_count,
            "char_count": char_count,
            "complexity": complexity,
            "has_question": has_question,
            "has_emotion": has_emotion,
            "estimated_reading_time": word_count / 200  # 假设每分钟200词
        }
    
    async def _generate_recommendations(self, content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """生成建议"""
        recommendations = []
        
        # 基于内容生成建议
        if "学习" in content or "教程" in content:
            recommendations.append("建议查看相关教程和文档")
            recommendations.append("可以尝试实践练习")
        
        if "问题" in content or "错误" in content:
            recommendations.append("建议检查错误日志")
            recommendations.append("可以尝试重启或重新配置")
        
        if "性能" in content or "速度" in content:
            recommendations.append("建议优化代码或配置")
            recommendations.append("可以监控系统资源使用情况")
        
        if not recommendations:
            recommendations.append("建议提供更多具体信息")
            recommendations.append("可以尝试分步骤解决问题")
        
        return {
            "recommendations": recommendations,
            "count": len(recommendations)
        }
    
    async def _synthesize_results(self, content: str, results: Dict[str, Any]) -> str:
        """综合分析结果"""
        sentiment = results.get("sentiment", {})
        intent = results.get("intent", {})
        context = results.get("context", {})
        recommendations = results.get("recommendation", {})
        
        # 构建综合响应
        response_parts = []
        
        # 基于情感调整语气
        if sentiment.get("sentiment") == "positive":
            response_parts.append("很高兴看到你的积极态度！")
        elif sentiment.get("sentiment") == "negative":
            response_parts.append("我理解你的困扰，让我来帮助你解决这个问题。")
        
        # 基于意图提供针对性回答
        primary_intent = intent.get("primary_intent", "general")
        if primary_intent == "查询":
            response_parts.append("关于你的查询，我建议：")
        elif primary_intent == "操作":
            response_parts.append("对于这个操作，请注意：")
        elif primary_intent == "建议":
            response_parts.append("基于你的需求，我的建议是：")
        elif primary_intent == "问题":
            response_parts.append("针对这个问题，解决方案是：")
        elif primary_intent == "学习":
            response_parts.append("对于学习这个主题，建议：")
        
        # 添加具体建议
        if recommendations.get("recommendations"):
            response_parts.extend(recommendations["recommendations"])
        
        # 基于上下文添加额外信息
        if context.get("complexity") == "complex":
            response_parts.append("由于问题比较复杂，建议分步骤处理。")
        
        if context.get("has_question"):
            response_parts.append("如果还有其他问题，随时告诉我。")
        
        return " ".join(response_parts) if response_parts else "我已经深入分析了你的需求，建议你提供更多具体信息以便我提供更精确的帮助。"


class ThinkingManager:
    """思考管理器"""
    
    def __init__(self, config: ThinkingConfig = None):
        self.config = config or ThinkingConfig()
        self.fast_engine = FastThinkingEngine(
            ai_config=self.config.ai_config,
            model=self.config.gpt4_fast_model
        )
        self.deep_engine = DeepThinkingEngine(
            ai_config=self.config.ai_config,
            model=self.config.gpt4_deep_model,
            max_workers=self.config.max_concurrent_deep
        )
        self.cache = ThinkingCache(self.config.cache_ttl) if self.config.enable_caching else None
        self.deep_thinking_semaphore = asyncio.Semaphore(self.config.max_concurrent_deep)
    
    async def think(self, request: ThinkingRequest) -> ThinkingResult:
        """执行思考"""
        # 检查缓存
        if self.cache:
            cached_result = self.cache.get(request.content, request.mode)
            if cached_result:
                logger.info(f"使用缓存结果: {request.user_id} - {request.session_id}")
                return cached_result
        
        # 确定思考模式
        mode = await self._determine_mode(request)
        
        # 执行思考
        if mode == ThinkingMode.FAST:
            result = await self.fast_engine.think(request.content, request.metadata)
        else:
            async with self.deep_thinking_semaphore:
                result = await self.deep_engine.think(request.content, request.metadata)
        
        # 缓存结果
        if self.cache:
            self.cache.set(request.content, result)
        
        # 执行回调
        if request.callback:
            try:
                await request.callback(result)
            except Exception as e:
                logger.error(f"执行回调时出错: {e}")
        
        return result
    
    async def _determine_mode(self, request: ThinkingRequest) -> ThinkingMode:
        """确定思考模式"""
        if request.mode != ThinkingMode.AUTO:
            return request.mode
        
        # 自动模式：基于内容特征和优先级决定
        content = request.content.lower()
        
        # 快速思考的条件
        fast_conditions = [
            len(content) < 20,  # 短内容
            request.priority >= 4,  # 高优先级
            any(word in content for word in ["你好", "谢谢", "再见", "ok", "yes", "no"]),  # 简单交互
            "?" not in content and "？" not in content,  # 不是问题
        ]
        
        if any(fast_conditions):
            return ThinkingMode.FAST
        
        # 深度思考的条件
        deep_conditions = [
            len(content) > 50,  # 长内容
            "问题" in content or "错误" in content or "故障" in content,  # 问题相关
            "建议" in content or "推荐" in content,  # 需要建议
            "学习" in content or "教程" in content,  # 学习相关
            request.priority <= 2,  # 低优先级（有更多时间思考）
        ]
        
        if any(deep_conditions):
            return ThinkingMode.DEEP
        
        # 默认使用快速思考
        return ThinkingMode.FAST
    
    async def batch_think(self, requests: List[ThinkingRequest]) -> List[ThinkingResult]:
        """批量思考"""
        tasks = [self.think(request) for request in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = {
            "config": {
                "mode": self.config.mode.value,
                "fast_threshold": self.config.fast_threshold,
                "deep_timeout": self.config.deep_timeout,
                "max_concurrent_deep": self.config.max_concurrent_deep,
                "enable_caching": self.config.enable_caching,
                "gpt4_fast_model": self.config.gpt4_fast_model,
                "gpt4_deep_model": self.config.gpt4_deep_model,
            }
        }
        
        if self.cache:
            stats["cache"] = self.cache.get_stats()
        
        return stats
    
    async def clear_cache(self):
        """清空缓存"""
        if self.cache:
            self.cache.clear()
            logger.info("思考缓存已清空")


# 便捷函数
async def create_thinking_manager(config: ThinkingConfig = None) -> ThinkingManager:
    """创建思考管理器"""
    return ThinkingManager(config)


async def quick_think(content: str, user_id: str = "default", session_id: str = None, ai_config: "AIConfig" = None) -> ThinkingResult:
    """快速思考"""
    thinking_config = ThinkingConfig(
        mode=ThinkingMode.FAST,
        ai_config=ai_config
    )
    manager = ThinkingManager(thinking_config)
    request = ThinkingRequest(
        user_id=user_id,
        session_id=session_id or f"quick_{int(time.time())}",
        content=content,
        mode=ThinkingMode.FAST
    )
    return await manager.think(request)


async def deep_think(content: str, user_id: str = "default", session_id: str = None, ai_config: "AIConfig" = None) -> ThinkingResult:
    """深度思考"""
    thinking_config = ThinkingConfig(
        mode=ThinkingMode.DEEP,
        ai_config=ai_config
    )
    manager = ThinkingManager(thinking_config)
    request = ThinkingRequest(
        user_id=user_id,
        session_id=session_id or f"deep_{int(time.time())}",
        content=content,
        mode=ThinkingMode.DEEP
    )
    return await manager.think(request)


async def auto_think(content: str, user_id: str = "default", session_id: str = None, ai_config: "AIConfig" = None) -> ThinkingResult:
    """自动思考"""
    thinking_config = ThinkingConfig(
        mode=ThinkingMode.AUTO,
        ai_config=ai_config
    )
    manager = ThinkingManager(thinking_config)
    request = ThinkingRequest(
        user_id=user_id,
        session_id=session_id or f"auto_{int(time.time())}",
        content=content,
        mode=ThinkingMode.AUTO
    )
    return await manager.think(request) 