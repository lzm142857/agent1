# 网站信息自动提取功能

## 功能概述

新增的网站信息自动提取功能能够自动读取网站中的信息和按钮，并将提取的内容保存到 `compute_agent_text.txt` 文件中。

## 主要特性

### 🆕 新增功能
- **自动网站信息提取**: 自动访问网站并提取页面信息
- **智能内容分析**: 提取链接、按钮、表单、导航等元素
- **结构化保存**: 将提取的信息以结构化格式保存到文件
- **自然语言支持**: 支持自然语言指令来触发信息提取
- **详细统计**: 提供页面元素的详细统计信息

### 📊 提取的信息类型

1. **页面基本信息**
   - 页面标题
   - 页面描述
   - H1标题列表

2. **链接信息**
   - 所有链接的文本和URL
   - 链接总数统计
   - 前20个链接的详细信息

3. **按钮信息**
   - 按钮文本和类型
   - 按钮总数统计
   - 前15个按钮的详细信息

4. **表单信息**
   - 表单方法和动作
   - 表单字段列表
   - 前10个表单的详细信息

5. **下拉菜单信息**
   - 下拉菜单选项
   - 菜单总数统计
   - 前10个下拉菜单的详细信息

6. **导航菜单信息**
   - 导航链接和文本
   - 导航项统计
   - 前15个导航项的详细信息

7. **页面内容摘要**
   - 文本内容长度
   - 图片信息
   - 内容预览（前500字符）

8. **详细信息**
   - 页面标题数量
   - 段落数量
   - 列表数量
   - 表格数量
   - 输入框数量
   - 文本区域数量

## 使用方法

### 方法1: 直接调用方法

```python
import asyncio
from compute_agent_main import ComputeAgentMain

async def main():
    agent = ComputeAgentMain(
        phone_agent_url="http://localhost:8000",
        output_dir="outputs",
        enable_browser=True,
        enable_system_ops=True
    )
    
    try:
        # 直接提取网站信息
        result = await agent.extract_and_save_website_info("https://www.baidu.com")
        
        if result.get('success'):
            print(f"✅ 成功提取网站信息")
            print(f"   保存文件: {result.get('saved_file')}")
        else:
            print(f"❌ 提取失败: {result.get('error')}")
    finally:
        await agent.stop()

asyncio.run(main())
```

### 方法2: 自然语言指令

支持以下自然语言指令：

```python
# 处理自然语言指令
task_data = {
    "content": "打开百度网站并读取其中的信息和按钮",
    "priority": 5
}

result = await agent.process_requirement(task_data)
```

支持的指令类型：
- "打开[网站]网站并读取其中的信息和按钮"
- "提取[网站]网站信息并保存"
- "分析[网站]网站信息"
- "读取网站信息并保存到文件"

### 方法3: 交互式使用

运行交互式示例：

```bash
python example_website_extraction.py
```

选择模式2进行交互式使用。

## 输出文件格式

提取的信息会保存到 `outputs/compute_agent_text.txt` 文件中，格式如下：

```
网站信息提取报告
============================================================
URL: https://www.example.com
提取时间: 2024-01-01 12:00:00
状态: 成功

1. 页面基本信息
------------------------------
标题: Example Domain
描述: This domain is for use in illustrative examples...
H1标题: Example Domain

2. 链接信息
------------------------------
总链接数: 15
前20个链接:
   1. More information... -> https://www.iana.org/domains/example
   2. 链接文本 -> 链接URL

3. 按钮信息
------------------------------
总按钮数: 5
按钮列表:
   1. 搜索 (submit)
   2. 登录 (button)
   ...

4. 表单信息
------------------------------
总表单数: 2
表单 1:
  方法: post
  动作: /search
  字段: query, type, submit

5. 下拉菜单信息
------------------------------
总下拉菜单数: 1
下拉菜单 1 (language):
   1. 中文
   2. English
   ...

6. 导航菜单信息
------------------------------
导航菜单项数: 8
   1. 首页 -> /
   2. 关于 -> /about
   ...

7. 页面内容摘要
------------------------------
文本内容长度: 1250 字符
文本内容预览 (前500字符):
This domain is for use in illustrative examples...

图片数量: 3
前10个图片:
   1. Logo -> /images/logo.png
   ...

8. 详细信息
------------------------------
页面标题数量: 5
页面段落数量: 12
页面列表数量: 3
页面表格数量: 1
页面输入框数量: 4
页面文本区域数量: 1

9. 执行统计
------------------------------
提取时间: 2024-01-01 12:00:00
处理状态: 完成
文件保存位置: outputs/compute_agent_text.txt
文件大小: 2048 字节
```

## 技术实现

### 核心方法

1. **`extract_and_save_website_info(url)`**
   - 主要的信息提取方法
   - 自动启动浏览器、导航、提取信息、保存文件

2. **`_extract_detailed_page_info()`**
   - 提取页面的详细信息
   - 包括标题、段落、列表、表格、输入框等

3. **AI文本分析器增强**
   - 新增 `extract_info` 动作类型
   - 支持自然语言指令识别

### 依赖组件

- **BrowserAutomation**: 浏览器自动化模块
- **AITextAnalyzer**: AI文本分析器
- **Playwright**: 浏览器控制引擎

## 运行示例

### 测试功能

```bash
# 运行网站信息提取测试
python test_website_extraction.py
```

### 使用示例

```bash
# 运行使用示例
python example_website_extraction.py
```

### 演示功能

```bash
# 运行演示
python demo_website_extraction.py
```

## 配置选项

### ComputeAgentMain 参数

- `phone_agent_url`: phone_agent的API地址
- `output_dir`: 输出目录（默认为 "outputs"）
- `enable_browser`: 是否启用浏览器自动化（默认为 True）
- `enable_system_ops`: 是否启用系统操作（默认为 True）

### 浏览器配置

- `headless`: 是否无头模式运行（默认为 True）
- `slow_mo`: 操作间隔时间（默认为 100 毫秒）

## 错误处理

### 常见错误及解决方案

1. **浏览器启动失败**
   - 检查 Playwright 是否正确安装
   - 运行 `playwright install` 安装浏览器

2. **网站访问失败**
   - 检查网络连接
   - 确认网站URL是否正确
   - 检查防火墙设置

3. **文件保存失败**
   - 检查输出目录权限
   - 确认磁盘空间充足

## 性能优化

### 建议配置

1. **批量处理**: 对于多个网站，建议间隔处理以避免被限制
2. **无头模式**: 使用 `headless=True` 提高性能
3. **超时设置**: 根据网站响应速度调整超时时间

### 资源管理

- 自动管理浏览器生命周期
- 异常情况下自动清理资源
- 支持异步操作，避免阻塞

## 扩展功能

### 未来可能的增强

1. **更多元素类型**: 支持更多HTML元素的提取
2. **内容过滤**: 根据关键词过滤提取的内容
3. **批量处理**: 支持批量处理多个网站
4. **数据导出**: 支持多种格式的数据导出
5. **实时监控**: 支持网站变化的实时监控

## 注意事项

1. **网站访问限制**: 某些网站可能有访问限制或反爬虫机制
2. **内容动态加载**: 对于使用JavaScript动态加载内容的网站，可能需要等待时间
3. **隐私考虑**: 请遵守网站的robots.txt和使用条款
4. **资源消耗**: 浏览器自动化会消耗一定的系统资源

## 许可证

本功能遵循项目的MIT许可证。 