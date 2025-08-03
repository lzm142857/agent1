# Compute Agent - 智能计算代理

基于 Playwright 实现的智能计算代理系统，支持网站信息提取、浏览器自动化、系统操作等功能。

## 新增功能：网站信息自动提取

🆕 **网站信息自动提取功能** - 能够自动读取网站中的信息和按钮，并保存到 `compute_agent_text.txt` 文件中。

### 功能特性

- 🖥️ **浏览器控制**: 支持启动、关闭、导航等基本操作
- 📸 **页面截图**: 支持全页面截图和可视区域截图
- 🔍 **DOM提取**: 提取页面元素信息、文本内容、链接、图片等
- 🖱️ **元素交互**: 点击、输入、选择下拉框等操作
- 📜 **页面滚动**: 支持上下左右滚动
- 🍪 **Cookie管理**: 获取和设置cookies
- ⚡ **JavaScript执行**: 执行自定义JavaScript代码
- ⏱️ **等待机制**: 等待元素出现、文本加载等
- 🔄 **异步支持**: 完全异步实现，支持上下文管理器
- 📊 **网站信息提取**: 自动提取网站信息并保存到文件
- 🤖 **智能分析**: 基于AI的文本分析和任务理解

## 功能特性

- 🖥️ **浏览器控制**: 支持启动、关闭、导航等基本操作
- 📸 **页面截图**: 支持全页面截图和可视区域截图
- 🔍 **DOM提取**: 提取页面元素信息、文本内容、链接、图片等
- 🖱️ **元素交互**: 点击、输入、选择下拉框等操作
- 📜 **页面滚动**: 支持上下左右滚动
- 🍪 **Cookie管理**: 获取和设置cookies
- ⚡ **JavaScript执行**: 执行自定义JavaScript代码
- ⏱️ **等待机制**: 等待元素出现、文本加载等
- 🔄 **异步支持**: 完全异步实现，支持上下文管理器

## 安装依赖

```bash
# 安装Python依赖
pip install -r requirements.txt

# 安装Playwright浏览器
playwright install
```

## 快速开始

### 网站信息提取功能

```python
import asyncio
from compute_agent_main import ComputeAgentMain

async def main():
    # 创建计算代理实例
    agent = ComputeAgentMain(
        phone_agent_url="http://localhost:8000",
        output_dir="outputs",
        enable_browser=True,
        enable_system_ops=True
    )
    
    try:
        # 方法1: 直接提取网站信息
        result = await agent.extract_and_save_website_info("https://www.baidu.com")
        
        if result.get('success'):
            print(f"✅ 成功提取网站信息")
            print(f"   保存文件: {result.get('saved_file')}")
        else:
            print(f"❌ 提取失败: {result.get('error')}")
        
        # 方法2: 通过自然语言指令
        task_data = {
            "content": "打开GitHub网站并读取其中的信息和按钮",
            "priority": 5
        }
        
        result = await agent.process_requirement(task_data)
        if result.success:
            print(f"✅ 任务处理成功: {result.result_data.get('message')}")
        
    finally:
        await agent.stop()

asyncio.run(main())
```

### 基础使用

```python
import asyncio
from browser_automation import BrowserAutomation

async def main():
    # 使用上下文管理器自动管理浏览器生命周期
    async with BrowserAutomation(headless=False) as browser:
        # 导航到网页
        await browser.navigate("https://www.example.com")
        
        # 截图
        screenshot_path = await browser.take_screenshot("example.png")
        print(f"截图已保存到: {screenshot_path}")
        
        # 提取页面信息
        page_info = await browser.extract_dom()
        print(f"页面标题: {page_info['title']}")

asyncio.run(main())
```

### 便捷函数

```python
import asyncio
from browser_automation import quick_screenshot, extract_page_content

async def main():
    # 快速截图
    screenshot_path = await quick_screenshot("https://www.python.org", "python.png")
    
    # 快速提取页面内容
    content = await extract_page_content("https://www.python.org")
    print(f"页面标题: {content['title']}")

asyncio.run(main())
```

## API 文档

### BrowserAutomation 类

#### 初始化参数

- `headless` (bool): 是否无头模式运行，默认 `True`
- `slow_mo` (int): 操作间隔时间(毫秒)，默认 `100`

#### 主要方法

##### 浏览器控制

- `start()`: 启动浏览器
- `close()`: 关闭浏览器
- `navigate(url, wait_until)`: 导航到指定URL

##### 截图功能

- `take_screenshot(path, full_page)`: 截取页面截图
  - `path`: 截图保存路径，可选
  - `full_page`: 是否截取完整页面，默认 `True`

##### DOM提取

- `extract_dom(selector)`: 提取DOM元素信息
  - `selector`: CSS选择器，可选，不提供则提取整个页面

##### 元素交互

- `click_element(selector, wait_for)`: 点击元素
- `fill_input(selector, value)`: 填充输入框
- `select_option(selector, value)`: 选择下拉框选项
- `scroll_to_element(selector)`: 滚动到指定元素
- `scroll_page(direction, amount)`: 滚动页面

##### 等待机制

- `wait_for_element(selector, timeout)`: 等待元素出现
- `wait_for_text(text, timeout)`: 等待文本出现
- `wait_for_load_state(state)`: 等待页面加载状态

##### 高级功能

- `get_cookies()`: 获取所有cookies
- `set_cookies(cookies)`: 设置cookies
- `evaluate_script(script)`: 执行JavaScript脚本

### 便捷函数

- `quick_screenshot(url, output_path, headless)`: 快速截图
- `extract_page_content(url, headless)`: 快速提取页面内容

## 使用示例

### 1. 基础网页操作

```python
async with BrowserAutomation(headless=False) as browser:
    await browser.navigate("https://www.baidu.com")
    
    # 搜索操作
    await browser.fill_input("#kw", "Python自动化")
    await browser.click_element("#su")
    
    # 等待结果加载
    await browser.wait_for_load_state()
    
    # 截图
    await browser.take_screenshot("search_result.png")
```

### 2. 表单填写

```python
async with BrowserAutomation(headless=False) as browser:
    await browser.navigate("https://httpbin.org/forms/post")
    
    # 填写表单
    await browser.fill_input('input[name="custname"]', "测试用户")
    await browser.fill_input('input[name="custtel"]', "13800138000")
    await browser.select_option('select[name="size"]', "medium")
```

### 3. DOM信息提取

```python
async with BrowserAutomation(headless=True) as browser:
    await browser.navigate("https://www.example.com")
    
    # 提取特定元素
    element_info = await browser.extract_dom("h1")
    print(f"H1元素: {element_info}")
    
    # 提取整个页面
    page_info = await browser.extract_dom()
    print(f"链接数量: {len(page_info['links'])}")
    print(f"图片数量: {len(page_info['images'])}")
```

### 4. 高级功能

```python
async with BrowserAutomation(headless=False) as browser:
    await browser.navigate("https://www.example.com")
    
    # 滚动页面
    await browser.scroll_page("down", 500)
    
    # 执行JavaScript
    result = await browser.evaluate_script("""
        () => {
            return {
                userAgent: navigator.userAgent,
                viewport: {
                    width: window.innerWidth,
                    height: window.innerHeight
                }
            }
        }
    """)
    
    # 获取cookies
    cookies = await browser.get_cookies()
```

## 网站信息提取功能详解

### 提取的信息类型

网站信息提取功能会自动提取以下信息并保存到 `compute_agent_text.txt` 文件：

1. **页面基本信息**
   - 页面标题
   - 页面描述
   - H1标题列表

2. **链接信息**
   - 所有链接的文本和URL
   - 链接总数统计

3. **按钮信息**
   - 按钮文本和类型
   - 按钮总数统计

4. **表单信息**
   - 表单方法和动作
   - 表单字段列表

5. **下拉菜单信息**
   - 下拉菜单选项
   - 菜单总数统计

6. **导航菜单信息**
   - 导航链接和文本
   - 导航项统计

7. **页面内容摘要**
   - 文本内容长度
   - 图片信息
   - 内容预览

8. **详细信息**
   - 页面标题数量
   - 段落数量
   - 列表数量
   - 表格数量
   - 输入框数量
   - 文本区域数量

### 使用方法

#### 1. 直接调用方法

```python
# 直接提取网站信息
result = await agent.extract_and_save_website_info("https://www.example.com")
```

#### 2. 自然语言指令

支持以下自然语言指令：

- "打开百度网站并读取其中的信息和按钮"
- "提取GitHub网站信息并保存"
- "分析Google网站信息"
- "读取网站信息并保存到文件"

#### 3. 交互式使用

运行交互式示例：

```bash
python example_website_extraction.py
```

选择模式2进行交互式使用。

### 输出文件格式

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

## 运行示例

```bash
# 运行网站信息提取测试
python test_website_extraction.py

# 运行使用示例
python example_website_extraction.py

# 运行完整示例
python example_usage.py

# 运行基础示例
python browser_automation.py
```

## 注意事项

1. **依赖安装**: 确保已安装 Playwright 并下载浏览器
2. **异步操作**: 所有操作都是异步的，需要使用 `async/await`
3. **资源管理**: 建议使用上下文管理器 (`async with`) 自动管理浏览器生命周期
4. **错误处理**: 添加适当的异常处理机制
5. **性能考虑**: 无头模式 (`headless=True`) 性能更好，适合批量操作

## 故障排除

### 常见问题

1. **ImportError: Playwright 未安装**
   ```bash
   pip install playwright
   playwright install
   ```

2. **浏览器启动失败**
   - 检查网络连接
   - 确认防火墙设置
   - 尝试使用不同的浏览器引擎

3. **元素定位失败**
   - 检查CSS选择器是否正确
   - 确认元素是否已加载
   - 增加等待时间

## 许可证

MIT License 