# Compute Agent (AI增强版)

一个功能强大的计算代理系统，支持自然语言理解和智能操作执行。

## 🚀 核心功能

### 🤖 AI文本分析
- **自然语言理解**: 支持中文自然语言指令
- **智能意图识别**: 自动识别用户操作意图
- **高精度分析**: 基于规则和关键词的智能分析
- **多领域支持**: 浏览器、系统、文件、网络操作

### 🌐 浏览器操作
- **智能网站访问**: "打开github" → 自动访问 https://github.com
- **网页截图**: 支持指定网站的截图功能
- **内容提取**: 自动提取网页内容
- **网页选项提取**: 智能提取页面中的链接、按钮、表单、下拉菜单等
- **自动保存**: 打开网页时自动保存详细信息到 `compute_agent_text.txt`
- **网站映射**: 内置常用网站快捷访问

### 💻 系统操作
- **系统控制**: 关机、重启、睡眠
- **系统监控**: 获取系统信息、进程管理
- **智能识别**: 自动识别系统相关指令

### 📁 文件操作
- **文件管理**: 创建、删除、搜索文件
- **目录操作**: 查看目录、创建文件夹
- **模式匹配**: 支持通配符文件搜索

### 🌍 网络操作
- **连接测试**: Ping测试、网络连通性检查
- **网络信息**: 获取IP地址、网络状态
- **带宽测试**: 网络速度测试

## 🎯 支持的指令示例

### 浏览器操作
```
打开github          → 访问 https://github.com (自动保存网页信息)
访问google          → 访问 https://www.google.com (自动保存网页信息)
打开百度            → 访问 https://www.baidu.com (自动保存网页信息)
截图www.baidu.com   → 对百度网站截图
获取百度网站的选项  → 提取百度页面的所有选项
分析github的菜单    → 提取GitHub的导航菜单
查看github的按钮    → 提取GitHub页面的按钮
```

### 系统操作
```
系统关机            → 执行系统关机
重启电脑            → 重启系统
查看系统信息        → 获取系统详细信息
```

### 文件操作
```
查看当前目录        → 列出当前目录文件
创建文件夹test      → 创建test文件夹
搜索文件*.txt       → 搜索所有txt文件
```

### 网络操作
```
ping 8.8.8.8       → 测试与8.8.8.8的连接
测试网络连接        → 检查网络连通性
查看网络信息        → 获取网络状态
```

## 🛠️ 安装和使用

### 安装依赖
```bash
pip install -r requirements.txt
playwright install
```

### 快速开始
```python
import asyncio
from compute_agent_main import ComputeAgentMain

async def main():
    # 创建代理实例
    agent = ComputeAgentMain(
        enable_browser=True,
        enable_system_ops=True
    )
    
    # 处理自然语言指令
    requirement = {
        'content': '打开github',
        'priority': 3
    }
    
    result = await agent.process_requirement(requirement)
    print(f"执行结果: {result.success}")

asyncio.run(main())
```

### 交互式测试
```bash
python test_main.py
```

## 📁 项目结构

```
compute_agent/
├── ai_text_analyzer.py      # AI文本分析模块
├── browser_automation.py    # 浏览器自动化
├── compute_agent_main.py    # 主程序
├── file_operations.py       # 文件操作
├── network_operations.py    # 网络操作
├── system_operations.py     # 系统操作
├── task_executor.py         # 任务执行器
├── api_client.py           # API客户端
├── test_main.py            # 交互式测试
├── demo_ai.py              # AI功能演示
└── requirements.txt        # 依赖列表
```

## 🔧 配置选项

### ComputeAgentMain 参数
- `phone_agent_url`: Phone Agent API地址
- `output_dir`: 输出目录
- `enable_browser`: 启用浏览器功能
- `enable_system_ops`: 启用系统操作
- `max_concurrent_tasks`: 最大并发任务数

## 🎮 使用示例

### 1. 基础使用
```python
from compute_agent_main import ComputeAgentMain

agent = ComputeAgentMain()
result = await agent.process_requirement({
    'content': '打开github',
    'priority': 3
})
```

### 2. 批量处理
```python
instructions = [
    '打开google',
    '查看系统信息',
    'ping 8.8.8.8'
]

for instruction in instructions:
    result = await agent.process_requirement({
        'content': instruction,
        'priority': 3
    })
    print(f"{instruction}: {result.success}")
```

### 3. AI分析器单独使用
```python
from ai_text_analyzer import AITextAnalyzer

analyzer = AITextAnalyzer()
result = analyzer.analyze_text("打开github")
print(f"操作类型: {result['action_type']}")
print(f"目标: {result['target']}")
```

### 4. 网页选项提取
```python
from browser_automation import BrowserAutomation

async with BrowserAutomation() as browser:
    options = await browser.get_page_options("https://www.github.com")
    print(f"链接数量: {len(options['options']['links'])}")
    print(f"按钮数量: {len(options['options']['buttons'])}")
    print(f"表单数量: {len(options['options']['forms'])}")
```

### 5. 自动保存网页信息
```python
from compute_agent_main import ComputeAgentMain

async def main():
    agent = ComputeAgentMain(enable_browser=True)
    await agent.start()
    
    # 打开网页并自动保存信息
    result = await agent.process_requirement({
        'content': '打开github',
        'priority': 3
    })
    
    if result.success:
        print(f"网页信息已保存到: {result.result_data.get('saved_file')}")
    
    await agent.stop()

asyncio.run(main())
```

## 🚀 高级功能

### 自定义网站映射
```python
# 在 ai_text_analyzer.py 中添加
self.website_mapping['mywebsite'] = 'https://www.mywebsite.com'
```

### 扩展操作类型
```python
# 在 ai_text_analyzer.py 中添加新的关键词
self.action_keywords['custom'] = {
    'myaction': ['我的操作', '自定义操作']
}
```

## 🔍 故障排除

### 常见问题

1. **浏览器启动失败**
   ```bash
   playwright install
   ```

2. **依赖安装失败**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **权限问题**
   - 系统操作需要管理员权限
   - 文件操作需要相应目录的读写权限

## 📈 性能优化

- 使用无头浏览器模式提高性能
- 合理设置并发任务数
- 及时清理临时文件
- 使用异步操作避免阻塞

## 🤝 贡献

欢迎提交Issue和Pull Request来改进项目！

## �� 许可证

MIT License 