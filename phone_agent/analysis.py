"""
高级流式AI分析器
支持与外部AI服务集成，实现真正的流式AI分析和响应
"""

'''
主要职责：
与外部AI服务集成，实现真正的流式AI分析和响应
提供多种AI服务提供商支持（OpenAI、Anthropic、Google等）
实现高级流式分析功能
核心功能：
AIStreamClient: AI流客户端基类
OpenAIStreamClient: OpenAI API集成
MockAIStreamClient: 模拟AI客户端（用于测试）
AdvancedStreamAnalyzer: 高级流式分析器
RealTimeStreamProcessor: 实时流处理器
WebSocketStreamHandler: WebSocket流处理器

'''


import asyncio
import json
import time
import aiohttp
from typing import AsyncGenerator, Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from stream_ai_analyzer import StreamAnalyzer, AnalysisResult, AnalysisType

logger = logging.getLogger(__name__)


class AIProvider(Enum):
    """AI服务提供商"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    DOUBAO = "doubao"
    LOCAL = "local"


@dataclass
class StreamConfig:
    """流配置"""
    chunk_size: int = 64
    buffer_size: int = 1024
    max_tokens: int = 1000
    temperature: float = 0.7
    stream: bool = True


@dataclass
class AIConfig:
    """AI服务配置"""
    # OpenAI配置
    openai_api_key: str = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-3.5-turbo"
    
    # Anthropic配置
    anthropic_api_key: str = None
    anthropic_base_url: str = "https://api.anthropic.com"
    anthropic_model: str = "claude-3-sonnet-20240229"
    
    # Google配置
    google_api_key: str = None
    google_base_url: str = "https://generativelanguage.googleapis.com"
    google_model: str = "gemini-pro"
    
    # 豆包配置
    doubao_api_key: str = None
    doubao_base_url: str = "https://api.doubao.com"
    doubao_fast_model: str = "doubao-fast-thinking"
    doubao_deep_model: str = "doubao-slow-thinking"
    
    # 通用配置
    default_provider: AIProvider = AIProvider.OPENAI
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    
    # 代理配置
    proxy_url: str = None
    proxy_auth: Dict[str, str] = None
    
    def get_api_key(self, provider: AIProvider) -> Optional[str]:
        """获取指定提供商的API密钥"""
        if provider == AIProvider.OPENAI:
            return self.openai_api_key
        elif provider == AIProvider.ANTHROPIC:
            return self.anthropic_api_key
        elif provider == AIProvider.GOOGLE:
            return self.google_api_key
        elif provider == AIProvider.DOUBAO:
            return self.doubao_api_key
        return None
    
    def get_base_url(self, provider: AIProvider) -> str:
        """获取指定提供商的基础URL"""
        if provider == AIProvider.OPENAI:
            return self.openai_base_url
        elif provider == AIProvider.ANTHROPIC:
            return self.anthropic_base_url
        elif provider == AIProvider.GOOGLE:
            return self.google_base_url
        elif provider == AIProvider.DOUBAO:
            return self.doubao_base_url
        return ""
    
    def get_model(self, provider: AIProvider) -> str:
        """获取指定提供商的默认模型"""
        if provider == AIProvider.OPENAI:
            return self.openai_model
        elif provider == AIProvider.ANTHROPIC:
            return self.anthropic_model
        elif provider == AIProvider.GOOGLE:
            return self.google_model
        elif provider == AIProvider.DOUBAO:
            return self.doubao_fast_model  # 默认使用快思考模型
        return "mock-model"
    
    def get_doubao_model(self, model_type: str = "fast") -> str:
        """获取豆包指定类型的模型"""
        if model_type == "fast":
            return self.doubao_fast_model
        elif model_type == "deep":
            return self.doubao_deep_model
        else:
            return self.doubao_fast_model  # 默认返回快思考模型
    
    def is_provider_configured(self, provider: AIProvider) -> bool:
        """检查指定提供商是否已配置"""
        api_key = self.get_api_key(provider)
        return api_key is not None and api_key.strip() != ""
    
    def get_available_providers(self) -> List[AIProvider]:
        """获取已配置的提供商列表"""
        available = []
        for provider in AIProvider:
            if self.is_provider_configured(provider):
                available.append(provider)
        return available
    
    def validate_config(self) -> Dict[str, Any]:
        """验证配置并返回验证结果"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "available_providers": []
        }
        
        # 检查是否有至少一个提供商配置
        available_providers = self.get_available_providers()
        validation_result["available_providers"] = available_providers
        
        if not available_providers:
            validation_result["warnings"].append("没有配置任何AI服务提供商，将使用模拟客户端")
        
        # 检查默认提供商是否可用
        if self.default_provider not in available_providers and self.default_provider != AIProvider.LOCAL:
            validation_result["warnings"].append(f"默认提供商 {self.default_provider.value} 未配置，将使用本地模拟")
        
        # 检查超时设置
        if self.timeout <= 0:
            validation_result["errors"].append("超时时间必须大于0")
            validation_result["valid"] = False
        
        # 检查重试次数
        if self.max_retries < 0:
            validation_result["errors"].append("重试次数不能为负数")
            validation_result["valid"] = False
        
        return validation_result


def create_ai_client(config: AIConfig = None, provider: AIProvider = None, model_type: str = "fast") -> "AIStreamClient":
    """根据配置创建AI客户端"""
    if config is None:
        config = AIConfig()
    
    # 如果指定了提供商，检查是否已配置
    if provider and config.is_provider_configured(provider):
        if provider == AIProvider.OPENAI:
            return OpenAIStreamClient(config)
        elif provider == AIProvider.ANTHROPIC:
            # TODO: 实现AnthropicStreamClient
            logger.warning("Anthropic客户端尚未实现，使用模拟客户端")
            return MockAIStreamClient(config)
        elif provider == AIProvider.GOOGLE:
            # TODO: 实现GoogleStreamClient
            logger.warning("Google客户端尚未实现，使用模拟客户端")
            return MockAIStreamClient(config)
        elif provider == AIProvider.DOUBAO:
            return DoubaoStreamClient(config, model_type)
    
    # 如果没有指定提供商或提供商未配置，使用默认逻辑
    available_providers = config.get_available_providers()
    
    if AIProvider.OPENAI in available_providers:
        return OpenAIStreamClient(config)
    elif AIProvider.ANTHROPIC in available_providers:
        # TODO: 实现AnthropicStreamClient
        logger.warning("Anthropic客户端尚未实现，使用模拟客户端")
        return MockAIStreamClient(config)
    elif AIProvider.GOOGLE in available_providers:
        # TODO: 实现GoogleStreamClient
        logger.warning("Google客户端尚未实现，使用模拟客户端")
        return MockAIStreamClient(config)
    elif AIProvider.DOUBAO in available_providers:
        return DoubaoStreamClient(config, model_type)
    else:
        # 没有可用的真实AI服务，使用模拟客户端
        logger.info("没有配置可用的AI服务，使用模拟客户端")
        return MockAIStreamClient(config)


def create_ai_config_from_env() -> AIConfig:
    """从环境变量创建AI配置"""
    import os
    
    config = AIConfig()
    
    # 从环境变量读取API密钥
    config.openai_api_key = os.getenv("OPENAI_API_KEY")
    config.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
    config.google_api_key = os.getenv("GOOGLE_API_KEY")
    config.doubao_api_key = os.getenv("DOUBAO_API_KEY")
    
    # 从环境变量读取基础URL（可选）
    if os.getenv("OPENAI_BASE_URL"):
        config.openai_base_url = os.getenv("OPENAI_BASE_URL")
    if os.getenv("ANTHROPIC_BASE_URL"):
        config.anthropic_base_url = os.getenv("ANTHROPIC_BASE_URL")
    if os.getenv("GOOGLE_BASE_URL"):
        config.google_base_url = os.getenv("GOOGLE_BASE_URL")
    if os.getenv("DOUBAO_BASE_URL"):
        config.doubao_base_url = os.getenv("DOUBAO_BASE_URL")
    
    # 从环境变量读取模型（可选）
    if os.getenv("OPENAI_MODEL"):
        config.openai_model = os.getenv("OPENAI_MODEL")
    if os.getenv("ANTHROPIC_MODEL"):
        config.anthropic_model = os.getenv("ANTHROPIC_MODEL")
    if os.getenv("GOOGLE_MODEL"):
        config.google_model = os.getenv("GOOGLE_MODEL")
    if os.getenv("DOUBAO_FAST_MODEL"):
        config.doubao_fast_model = os.getenv("DOUBAO_FAST_MODEL")
    if os.getenv("DOUBAO_DEEP_MODEL"):
        config.doubao_deep_model = os.getenv("DOUBAO_DEEP_MODEL")
    
    # 从环境变量读取默认提供商
    default_provider = os.getenv("DEFAULT_AI_PROVIDER", "openai")
    try:
        config.default_provider = AIProvider(default_provider)
    except ValueError:
        config.default_provider = AIProvider.OPENAI
    
    # 从环境变量读取其他配置
    if os.getenv("AI_TIMEOUT"):
        config.timeout = int(os.getenv("AI_TIMEOUT"))
    if os.getenv("AI_MAX_RETRIES"):
        config.max_retries = int(os.getenv("AI_MAX_RETRIES"))
    if os.getenv("AI_RETRY_DELAY"):
        config.retry_delay = float(os.getenv("AI_RETRY_DELAY"))
    
    # 代理配置
    config.proxy_url = os.getenv("AI_PROXY_URL")
    if os.getenv("AI_PROXY_USER") and os.getenv("AI_PROXY_PASS"):
        config.proxy_auth = {
            "username": os.getenv("AI_PROXY_USER"),
            "password": os.getenv("AI_PROXY_PASS")
        }
    
    return config


def create_ai_config_from_file(config_path: str) -> AIConfig:
    """从配置文件创建AI配置"""
    import json
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        config = AIConfig()
        
        # 更新配置
        for key, value in config_data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        return config
    except FileNotFoundError:
        logger.warning(f"配置文件 {config_path} 不存在，使用默认配置")
        return AIConfig()
    except json.JSONDecodeError:
        logger.error(f"配置文件 {config_path} 格式错误，使用默认配置")
        return AIConfig()


@dataclass
class AIRequest:
    """AI请求"""
    prompt: str
    config: StreamConfig
    context: Dict[str, Any] = None


@dataclass
class AIResponse:
    """AI响应"""
    content: str
    provider: AIProvider
    model: str
    usage: Dict[str, Any] = None
    finish_reason: str = None


class AIStreamClient:
    """AI流客户端基类"""
    
    def __init__(self, config: AIConfig = None, provider: AIProvider = None):
        self.config = config or AIConfig()
        self.provider = provider or self.config.default_provider
        self.api_key = self.config.get_api_key(self.provider)
        self.base_url = self.config.get_base_url(self.provider)
        self.model = self.config.get_model(self.provider)
        self.session = None
        
    def _create_session(self):
        """创建aiohttp会话，支持代理和超时配置"""
        timeout = aiohttp.ClientTimeout(total=self.config.timeout)
        connector = aiohttp.TCPConnector(
            limit=100,
            limit_per_host=30,
            ttl_dns_cache=300,
            use_dns_cache=True,
            keepalive_timeout=30
        )
        
        # 配置代理
        proxy = None
        if self.config.proxy_url:
            if self.config.proxy_auth:
                proxy = f"http://{self.config.proxy_auth['username']}:{self.config.proxy_auth['password']}@{self.config.proxy_url}"
            else:
                proxy = self.config.proxy_url
        
        return aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            headers={
                "User-Agent": "PhoneAgent/1.0"
            }
        )
        
    async def __aenter__(self):
        self.session = self._create_session()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            
    async def stream_completion(self, request: AIRequest) -> AsyncGenerator[AIResponse, None]:
        """流式完成（子类实现）"""
        raise NotImplementedError


class OpenAIStreamClient(AIStreamClient):
    """OpenAI流客户端"""
    
    def __init__(self, config: AIConfig = None):
        super().__init__(config, AIProvider.OPENAI)
        
    async def stream_completion(self, request: AIRequest) -> AsyncGenerator[AIResponse, None]:
        """OpenAI流式完成"""
        # 确保session已初始化
        if self.session is None:
            self.session = self._create_session()
            
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model,
            "messages": [{"role": "user", "content": request.prompt}],
            "max_tokens": request.config.max_tokens,
            "temperature": request.config.temperature,
            "stream": request.config.stream
        }
        
        # 重试机制
        for attempt in range(self.config.max_retries + 1):
            try:
                async with self.session.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=data
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"OpenAI API错误: {response.status} - {error_text}")
                        if response.status == 401:
                            raise ValueError("API密钥无效")
                        elif response.status == 429:
                            raise ValueError("请求频率过高，请稍后重试")
                        else:
                            raise ValueError(f"API请求失败: {response.status}")
                    
                    async for line in response.content:
                        if line:
                            line = line.decode('utf-8').strip()
                            if line.startswith('data: '):
                                data_str = line[6:]
                                if data_str == '[DONE]':
                                    break
                                try:
                                    data = json.loads(data_str)
                                    if 'choices' in data and data['choices']:
                                        choice = data['choices'][0]
                                        if 'delta' in choice and 'content' in choice['delta']:
                                            yield AIResponse(
                                                content=choice['delta']['content'],
                                                provider=AIProvider.OPENAI,
                                                model=self.model,
                                                usage=data.get('usage'),
                                                finish_reason=choice.get('finish_reason')
                                            )
                                except json.JSONDecodeError:
                                    continue
                break  # 成功完成，跳出重试循环
                
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.warning(f"网络连接错误 (尝试 {attempt + 1}/{self.config.max_retries + 1}): {e}")
                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    raise ValueError(f"网络连接失败，已重试 {self.config.max_retries + 1} 次: {e}")
            except Exception as e:
                logger.error(f"OpenAI API调用失败: {e}")
                raise


class MockAIStreamClient(AIStreamClient):
    """模拟AI流客户端（用于测试）"""
    
    def __init__(self, config: AIConfig = None):
        super().__init__(config, AIProvider.LOCAL)
    
    async def stream_completion(self, request: AIRequest) -> AsyncGenerator[AIResponse, None]:
        """模拟流式响应"""
        responses = [
            "这是一个",
            "流式AI",
            "分析的",
            "示例响应。",
            "它模拟了",
            "真实的AI",
            "流式输出。"
        ]
        
        for response in responses:
            yield AIResponse(
                content=response,
                provider=AIProvider.LOCAL,
                model="mock-model",
                finish_reason=None
            )
            await asyncio.sleep(0.1)  # 模拟延迟


class DoubaoStreamClient(AIStreamClient):
    """豆包AI流客户端"""
    
    def __init__(self, config: AIConfig = None, model_type: str = "fast"):
        super().__init__(config, AIProvider.DOUBAO)
        self.model_type = model_type
        self.model = config.get_doubao_model(model_type) if config else "doubao-fast-thinking"
    
    async def stream_completion(self, request: AIRequest) -> AsyncGenerator[AIResponse, None]:
        """豆包流式响应"""
        if not self.api_key:
            raise ValueError("豆包API密钥未配置")
        
        # 构建豆包API请求
        data = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": request.prompt}
            ],
            "max_tokens": request.config.max_tokens,
            "temperature": request.config.temperature,
            "stream": request.config.stream
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # 发送请求到豆包API
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=aiohttp.ClientTimeout(total=self.config.timeout if self.config else 30)
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"豆包API请求失败: {response.status} - {error_text}")
                
                async for line in response.content:
                    if line:
                        line = line.decode('utf-8').strip()
                        if line.startswith('data: '):
                            data_str = line[6:]
                            if data_str == '[DONE]':
                                break
                            try:
                                data = json.loads(data_str)
                                if 'choices' in data and data['choices']:
                                    choice = data['choices'][0]
                                    if 'delta' in choice and 'content' in choice['delta']:
                                        yield AIResponse(
                                            content=choice['delta']['content'],
                                            provider=AIProvider.DOUBAO,
                                            model=self.model,
                                            usage=data.get('usage'),
                                            finish_reason=choice.get('finish_reason')
                                        )
                            except json.JSONDecodeError:
                                continue


class AdvancedStreamAnalyzer(StreamAnalyzer):
    """高级流式分析器"""
    
    def __init__(self, ai_client: "AIStreamClient" = None, stream_config: StreamConfig = None, ai_config: AIConfig = None):
        super().__init__()
        self.ai_client = ai_client or create_ai_client(ai_config)
        self.stream_config = stream_config or StreamConfig()
        self.ai_config = ai_config or AIConfig()
        self.context_buffer = []
        self.max_context_length = 1000
        
    async def analyze_chunk(self, chunk: str) -> Optional[AnalysisResult]:
        """使用AI分析数据块"""
        if not chunk.strip():
            return None
            
        # 添加到上下文缓冲区
        self.context_buffer.append(chunk)
        
        # 限制上下文长度
        if len(''.join(self.context_buffer)) > self.max_context_length:
            self.context_buffer = self.context_buffer[-5:]  # 保留最后5个块
            
        # 构建完整上下文
        full_context = ''.join(self.context_buffer)
        
        # 创建AI请求
        request = AIRequest(
            prompt=f"请分析以下文本内容：{full_context}",
            config=self.stream_config
        )
        
        # 获取AI响应
        response_content = ""
        async for response in self.ai_client.stream_completion(request):
            response_content += response.content
            
        if response_content:
            return AnalysisResult(
                content=chunk,
                analysis_type=AnalysisType.TEXT,
                confidence=0.8,
                metadata={
                    "ai_response": response_content,
                    "context_length": len(full_context),
                    "provider": response.provider.value,
                    "model": response.model
                },
                timestamp=time.time()
            )
        
        return None


class RealTimeStreamProcessor:
    """实时流处理器"""
    
    def __init__(self, ai_client: "AIStreamClient" = None, ai_config: AIConfig = None):
        self.ai_client = ai_client or create_ai_client(ai_config)
        self.ai_config = ai_config or AIConfig()
        self.input_buffer = ""
        self.analysis_queue = asyncio.Queue()
        self.output_queue = asyncio.Queue()
        self.is_running = False
        
    async def start(self):
        """启动处理器"""
        self.is_running = True
        await asyncio.gather(
            self._input_processor(),
            self._ai_processor(),
            self._output_processor()
        )
        
    async def stop(self):
        """停止处理器"""
        self.is_running = False
        
    async def add_input(self, text: str):
        """添加输入"""
        await self.analysis_queue.put(text)
        
    async def get_output(self) -> AsyncGenerator[str, None]:
        """获取输出流"""
        while self.is_running or not self.output_queue.empty():
            try:
                output = await asyncio.wait_for(self.output_queue.get(), timeout=1.0)
                yield output
            except asyncio.TimeoutError:
                continue
                
    async def _input_processor(self):
        """输入处理器"""
        while self.is_running:
            try:
                text = await asyncio.wait_for(self.analysis_queue.get(), timeout=0.1)
                self.input_buffer += text
                
                # 当缓冲区达到一定大小时触发分析
                if len(self.input_buffer) >= 50:
                    await self._trigger_analysis()
                    
            except asyncio.TimeoutError:
                continue
                
    async def _trigger_analysis(self):
        """触发AI分析"""
        if not self.input_buffer:
            return
            
        # 创建分析请求
        request = AIRequest(
            prompt=f"实时分析以下输入：{self.input_buffer}",
            config=StreamConfig(chunk_size=32, max_tokens=200)
        )
        
        # 获取AI响应
        response_content = ""
        async for response in self.ai_client.stream_completion(request):
            response_content += response.content
            # 实时输出部分响应
            await self.output_queue.put(f"AI分析: {response.content}")
            
        # 输出完整分析
        await self.output_queue.put(f"完整分析: {response_content}")
        
        # 清空缓冲区
        self.input_buffer = ""
        
    async def _ai_processor(self):
        """AI处理器"""
        while self.is_running:
            await asyncio.sleep(0.1)
            
    async def _output_processor(self):
        """输出处理器"""
        while self.is_running:
            await asyncio.sleep(0.1)








 