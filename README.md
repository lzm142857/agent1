# Agent1 项目

这是一个包含多个AI代理的Python项目，主要包含两个核心模块：

## 项目结构

```
agent1/
├── compute_agent/          # 计算代理模块
│   ├── ai_text_analyzer.py
│   ├── api_client.py
│   ├── browser_automation.py
│   ├── compute_agent_main.py
│   ├── file_operations.py
│   ├── network_operations.py
│   ├── system_operations.py
│   ├── task_executor.py
│   ├── requirements.txt
│   └── README.md
├── phone_agent/            # 语音代理模块
│   ├── agent_main.py
│   ├── ai_config.json
│   ├── analysis.py
│   ├── models.py
│   ├── voice_agent.py
│   ├── stream_ai_analyzer.py
│   ├── thinking_modes.py
│   ├── requirements.txt
│   └── README.md
└── README.md
```

## 功能特性

### Compute Agent (计算代理)
- AI文本分析
- 浏览器自动化
- 文件操作
- 网络操作
- 系统操作
- 任务执行器

### Phone Agent (语音代理)
- 语音识别和处理
- AI配置管理
- 流式AI分析
- 多种思考模式
- 语音交互

## 安装和运行

### 环境要求
- Python 3.7+
- 相关依赖包（见各模块的requirements.txt）

### 安装步骤
1. 克隆仓库
```bash
git clone <your-repo-url>
cd agent1
```

2. 创建虚拟环境
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或
.venv\Scripts\activate     # Windows
```

3. 安装依赖
```bash
# 安装compute_agent依赖
cd compute_agent
pip install -r requirements.txt

# 安装phone_agent依赖
cd ../phone_agent
pip install -r requirements.txt
```

## 使用方法

### 运行计算代理
```bash
cd compute_agent
python compute_agent_main.py
```

### 运行语音代理
```bash
cd phone_agent
python agent_main.py
```

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。

## 许可证

[在此添加您的许可证信息] 