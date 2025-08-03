# Phone Agent 语音识别与需求分析系统

## 概述

Phone Agent 是一个集成了语音识别、需求分析和AI处理功能的智能系统。它能够处理文本和语音输入，分析用户需求，并生成相应的建议和行动方案。所有思考过程都会被保存到 `phone_agent_text.txt` 文件中，供其他agent调用和参考。

## 主要功能

1. **语音识别**: 支持语音文件处理和实时语音输入
2. **需求分析**: 使用AI分析用户需求类型、优先级和紧急程度
3. **思考模式**: 支持快速思考和深度思考两种模式
4. **队列处理**: 支持异步队列处理，提高系统性能
5. **思考记录**: 自动保存所有思考过程到文件
6. **历史查询**: 提供API供其他agent查询历史思考内容

## 安装和配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置AI服务

设置环境变量或创建配置文件：

```bash
# OpenAI配置
export OPENAI_API_KEY="your_openai_api_key"

# 或者创建配置文件 ai_config.json
{
    "primary_provider": "openai",
    "api_keys": {
        "openai": "your_openai_api_key"
    }
}
```

## 使用方法

### 1. 命令行使用

#### 直接处理文本
```bash
python main.py --text "我的手机无法开机，需要帮助"
```

#### 交互模式
```bash
python main.py --mode interactive
```

#### 处理语音文件
```bash
python main.py --mode voice --input audio_file.wav
```

#### 指定输出目录
```bash
python main.py --text "需要帮助" --output-dir my_outputs
```

### 2. 编程接口使用

```python
import asyncio
from main import PhoneAgentSystem

async def main():
    # 创建系统实例
    system = PhoneAgentSystem(output_dir="outputs")
    
    # 初始化系统
    if not await system.initialize():
        print("初始化失败")
        return
    
    # 处理文本输入
    result = await system.process_text_input("我的手机无法开机", "user_001")
    
    if result:
        print(f"需求类型: {result['primary_requirement_type']}")
        print(f"总结: {result['summary']}")
    
    # 获取历史思考内容
    history = system.get_thinking_history(limit=10)
    
    # 获取特定会话的思考上下文
    context = system.get_thinking_context("session_id")
    
    # 关闭系统
    await system.shutdown()

asyncio.run(main())
```

## 输出文件

### phone_agent_text.txt

每次调用agent后，系统会自动将思考内容保存到 `phone_agent_text.txt` 文件中，包含：

- 会话信息（会话ID、时间戳、用户ID）
- 需求分析结果
- 思考过程（快速思考和深度思考）
- 生成的建议和行动方案
- 文本和语音输出内容

文件格式示例：
```
=== 会话 text_session_1234567890 - 2025-08-02 14:30:00 ===
用户ID: user_001
主要需求类型: 技术支持
总结: 用户手机无法开机，需要技术支持

需求分析:
  1. 类型: 技术支持
     内容: 手机无法开机
     优先级: 4
     置信度: 0.85
     情感: 中性
     紧急程度: 高

思考过程:
  1. 思考模式: fast
     处理时间: 0.5秒
     置信度: 0.8
     思考内容: 用户遇到设备故障，需要立即提供解决方案

  2. 思考模式: deep
     处理时间: 3.2秒
     置信度: 0.9
     思考内容: 分析可能的原因：电池问题、系统故障、硬件损坏等

生成建议:
  1. 请尝试长按电源键重启设备
  2. 检查充电器和充电线是否正常
  3. 联系技术支持热线

下一步行动:
  1. 立即处理
  2. 创建工单
  3. 分配技术支持

文本输出:
根据您的描述，手机无法开机可能有多种原因。建议您先尝试长按电源键15秒进行强制重启...

语音输出:
根据您的描述，手机无法开机可能有多种原因。建议您先尝试长按电源键15秒进行强制重启...

================================================================================
```

## API接口

### 获取历史思考内容

```python
def get_thinking_history(self, limit: int = 10) -> List[Dict[str, Any]]:
    """
    获取历史思考内容，供其他agent调用
    
    Args:
        limit: 返回的会话数量限制
        
    Returns:
        历史会话列表，每个会话包含session_id、timestamp和content
    """
```

### 获取思考上下文

```python
def get_thinking_context(self, session_id: str = None) -> str:
    """
    获取特定会话的思考上下文，供其他agent调用
    
    Args:
        session_id: 会话ID，如果为None则返回最近的内容
        
    Returns:
        思考上下文字符串
    """
```

## 系统架构

```
PhoneAgentSystem
├── VoiceAgent (语音处理)
├── AgentMain (主处理逻辑)
├── ThinkingManager (思考管理)
├── QueueManager (队列管理)
└── VoiceRecognitionClient (语音识别)
```

## 配置选项

### ThinkingConfig 配置

```python
thinking_config = ThinkingConfig(
    enable_caching=True,      # 启用缓存
    cache_ttl=300.0,         # 缓存生存时间（秒）
    fast_threshold=0.5,      # 快速思考阈值
    deep_timeout=30.0,       # 深度思考超时时间
    max_concurrent_deep=3    # 最大并发深度思考数
)
```

### AIConfig 配置

```python
ai_config = AIConfig(
    default_provider=AIProvider.OPENAI,
    timeout=30,
    max_retries=3,
    temperature=0.7,
    max_tokens=1000
)
```

## 错误处理

系统具有完善的错误处理机制：

1. **网络连接失败**: 自动重试，使用模拟客户端作为备选
2. **AI服务不可用**: 回退到规则分析
3. **文件操作失败**: 记录错误日志，不影响主流程
4. **处理失败**: 保存错误信息到思考文件

## 日志

系统会生成详细的日志文件 `phone_agent.log`，包含：

- 系统初始化信息
- 处理过程日志
- 错误和警告信息
- 性能统计

## 示例和测试

运行示例：
```bash
python example_usage.py
```

运行测试：
```bash
python test_main.py
```

## 注意事项

1. 确保有足够的磁盘空间存储思考文件
2. 定期清理旧的思考文件以节省空间
3. 在生产环境中建议配置真实的AI服务
4. 注意API密钥的安全性

## 扩展功能

系统支持以下扩展：

1. 添加新的AI服务提供商
2. 自定义思考模式
3. 集成真实的语音识别服务
4. 添加数据库存储支持
5. 实现Web API接口 