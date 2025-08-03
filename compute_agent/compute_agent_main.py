"""
Compute Agent 主程序
负责接收phone_agent的需求，分析并执行相应的电脑操作
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import os
import sys

# 导入自定义模块
from task_executor import TaskExecutor
from system_operations import SystemOperations
from file_operations import FileOperations
from network_operations import NetworkOperations
from browser_automation import BrowserAutomation
from api_client import PhoneAgentAPIClient
from ai_text_analyzer import AITextAnalyzer, analyze_user_input

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('compute_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class ComputeTask:
    """计算任务结构"""
    task_id: str
    task_type: str  # 任务类型：system, file, network, browser, custom
    description: str
    parameters: Dict[str, Any]
    priority: int = 3  # 1-5，5为最高
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: float = None
    completed_at: Optional[float] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = time.time()


@dataclass
class ComputeResult:
    """计算结果结构"""
    task_id: str
    success: bool
    result_data: Dict[str, Any]
    execution_time: float
    timestamp: float
    error_message: Optional[str] = None


class ComputeAgentMain:
    """计算代理主类"""
    
    def __init__(self, 
                 phone_agent_url: str = "http://localhost:8000",
                 output_dir: str = "outputs",
                 enable_browser: bool = True,
                 enable_system_ops: bool = True):
        """
        初始化计算代理
        
        Args:
            phone_agent_url: phone_agent的API地址
            output_dir: 输出目录
            enable_browser: 是否启用浏览器自动化
            enable_system_ops: 是否启用系统操作
        """
        self.phone_agent_url = phone_agent_url
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 初始化各个模块
        self.task_executor = TaskExecutor()
        self.system_ops = SystemOperations() if enable_system_ops else None
        self.file_ops = FileOperations()
        self.network_ops = NetworkOperations()
        self.browser_automation = None
        self.api_client = PhoneAgentAPIClient(phone_agent_url)
        self.ai_analyzer = AITextAnalyzer()
        
        # 任务队列和状态
        self.task_queue: List[ComputeTask] = []
        self.completed_tasks: Dict[str, ComputeResult] = {}
        self.is_running = False
        
        # 初始化浏览器自动化（如果需要）
        if enable_browser:
            try:
                self.browser_automation = BrowserAutomation()
                logger.info("浏览器自动化模块已初始化")
            except Exception as e:
                logger.warning(f"浏览器自动化初始化失败: {e}")
        
        logger.info("Compute Agent 初始化完成")
    
    async def start(self):
        """启动计算代理"""
        if self.is_running:
            logger.warning("Compute Agent 已在运行")
            return
        
        self.is_running = True
        logger.info("Compute Agent 已启动")
        
        # 启动任务处理循环
        asyncio.create_task(self._task_processing_loop())
        
        # 启动需求监听
        asyncio.create_task(self._requirement_listening_loop())
    
    async def stop(self):
        """停止计算代理"""
        self.is_running = False
        logger.info("Compute Agent 已停止")
        
        # 关闭浏览器
        if self.browser_automation:
            await self.browser_automation.close()
    
    async def process_requirement(self, requirement: Dict[str, Any]) -> ComputeResult:
        """
        处理来自phone_agent的需求
        
        Args:
            requirement: 需求数据
            
        Returns:
            执行结果
        """
        try:
            # 分析需求类型
            task_type = self._analyze_requirement_type(requirement)
            
            # 创建计算任务
            task = ComputeTask(
                task_id=f"task_{int(time.time() * 1000)}",
                task_type=task_type,
                description=requirement.get('content', ''),
                parameters=requirement,
                priority=requirement.get('priority', 3)
            )
            
            # 添加到任务队列
            self.task_queue.append(task)
            logger.info(f"添加任务到队列: {task.task_id} - {task.description}")
            
            # 执行任务
            result = await self._execute_task(task)
            
            # 保存结果
            self.completed_tasks[task.task_id] = result
            
            return result
            
        except Exception as e:
            logger.error(f"处理需求时出错: {e}")
            return ComputeResult(
                task_id="error",
                success=False,
                result_data={},
                execution_time=0,
                timestamp=time.time(),
                error_message=str(e)
            )
    
    def _analyze_requirement_type(self, requirement: Dict[str, Any]) -> str:
        """分析需求类型"""
        content = requirement.get('content', '')
        
        # 使用AI分析器分析文本
        analysis_result = self.ai_analyzer.analyze_text(content)
        
        # 根据分析结果返回任务类型
        action_type = analysis_result.get('action_type', 'custom')
        
        # 映射到任务类型
        type_mapping = {
            'browser': 'browser',
            'system': 'system',
            'file': 'file',
            'network': 'network',
            'custom': 'custom'
        }
        
        return type_mapping.get(action_type, 'custom')
    
    async def _execute_task(self, task: ComputeTask) -> ComputeResult:
        """执行具体任务"""
        start_time = time.time()
        
        try:
            task.status = "running"
            logger.info(f"开始执行任务: {task.task_id}")
            
            # 根据任务类型执行相应操作
            if task.task_type == 'system':
                result_data = await self._execute_system_task(task)
            elif task.task_type == 'file':
                result_data = await self._execute_file_task(task)
            elif task.task_type == 'network':
                result_data = await self._execute_network_task(task)
            elif task.task_type == 'browser':
                result_data = await self._execute_browser_task(task)
            else:
                result_data = await self._execute_custom_task(task)
            
            execution_time = time.time() - start_time
            task.status = "completed"
            task.completed_at = time.time()
            
            return ComputeResult(
                task_id=task.task_id,
                success=True,
                result_data=result_data,
                execution_time=execution_time,
                timestamp=time.time()
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            task.status = "failed"
            task.error_message = str(e)
            task.completed_at = time.time()
            
            logger.error(f"任务执行失败: {task.task_id} - {e}")
            
            return ComputeResult(
                task_id=task.task_id,
                success=False,
                result_data={},
                execution_time=execution_time,
                timestamp=time.time(),
                error_message=str(e)
            )
    
    async def _execute_system_task(self, task: ComputeTask) -> Dict[str, Any]:
        """执行系统任务"""
        if not self.system_ops:
            raise RuntimeError("系统操作模块未启用")
        
        # 使用AI分析器分析任务
        analysis_result = self.ai_analyzer.analyze_text(task.description)
        action = analysis_result.get('action', 'unknown')
        
        if action == 'shutdown':
            return self.system_ops.shutdown_system()
        elif action == 'restart':
            return self.system_ops.restart_system()
        elif action == 'sleep':
            return {"message": "系统睡眠功能暂未实现"}
        elif action == 'info':
            return self.system_ops.get_system_info()
        else:
            # 默认返回系统信息
            return self.system_ops.get_system_info()
    
    async def _execute_file_task(self, task: ComputeTask) -> Dict[str, Any]:
        """执行文件任务"""
        # 使用AI分析器分析任务
        analysis_result = self.ai_analyzer.analyze_text(task.description)
        action = analysis_result.get('action', 'unknown')
        parameters = analysis_result.get('parameters', {})
        
        if action == 'create':
            # 创建文件或文件夹
            path = self._extract_path_from_content(task.description)
            file_type = parameters.get('file_type')
            if file_type == '文件夹' or '文件夹' in task.description:
                return self.file_ops.create_directory(path)
            else:
                return {"message": f"创建{file_type or '文件'}功能暂未实现"}
        elif action == 'delete':
            # 删除文件或文件夹
            path = self._extract_path_from_content(task.description)
            if os.path.isdir(path):
                return self.file_ops.delete_directory(path)
            else:
                return self.file_ops.delete_file(path)
        elif action == 'search':
            # 搜索文件
            pattern = parameters.get('pattern') or self._extract_search_pattern(task.description)
            return self.file_ops.search_files(".", pattern)
        elif action == 'list':
            # 列出文件
            return self.file_ops.list_directory(".")
        else:
            # 默认列出文件
            return self.file_ops.list_directory(".")
    
    async def _execute_network_task(self, task: ComputeTask) -> Dict[str, Any]:
        """执行网络任务"""
        # 使用AI分析器分析任务
        analysis_result = self.ai_analyzer.analyze_text(task.description)
        action = analysis_result.get('action', 'unknown')
        target = analysis_result.get('target')
        
        if action == 'ping':
            host = target or self._extract_host_from_content(task.description)
            return self.network_ops.ping_host(host)
        elif action == 'ip':
            return self.network_ops.get_network_info()
        elif action == 'speed':
            return self.network_ops.test_bandwidth()
        else:
            # 默认返回网络信息
            return self.network_ops.get_network_info()
    
    async def _execute_browser_task(self, task: ComputeTask) -> Dict[str, Any]:
        """执行浏览器任务"""
        if not self.browser_automation:
            raise RuntimeError("浏览器自动化模块未启用")
        
        # 使用AI分析器分析任务
        analysis_result = self.ai_analyzer.analyze_text(task.description)
        action = analysis_result.get('action', 'unknown')
        target = analysis_result.get('target')
        
        # 确保浏览器已启动
        try:
            await self.browser_automation.start()
        except Exception as e:
            logger.error(f"启动浏览器失败: {e}")
            return {"error": f"启动浏览器失败: {e}"}
        
        try:
            if action == 'screenshot':
                # 截图操作
                url = target or self._extract_url_from_content(task.description)
                result = await self.browser_automation.quick_screenshot(url)
                return {"screenshot_path": result, "url": url}
            elif action == 'extract':
                # 内容提取操作
                url = target or self._extract_url_from_content(task.description)
                result = await self.browser_automation.extract_page_content(url)
                return {"page_content": result, "url": url}
            elif action == 'options':
                # 获取页面选项操作
                url = target or self._extract_url_from_content(task.description)
                if url:
                    result = await self.browser_automation.get_page_options(url)
                    return {"page_options": result, "url": url, "message": f"已获取网站选项: {url}"}
                else:
                    return {"error": "未找到要获取选项的网站"}
            elif action == 'open':
                # 打开网站操作
                url = target or self._extract_url_from_content(task.description)
                if url:
                    # 使用新的网站信息提取方法
                    result = await self.extract_and_save_website_info(url)
                    return result
                else:
                    return {"error": "未找到要打开的网站"}
            elif action == 'extract_info':
                # 提取网站信息操作
                url = target or self._extract_url_from_content(task.description)
                if url:
                    # 使用专门的网站信息提取方法
                    result = await self.extract_and_save_website_info(url)
                    return result
                else:
                    return {"error": "未找到要提取信息的网站"}
            else:
                # 默认操作
                url = self._extract_url_from_content(task.description)
                if url:
                    result = await self.browser_automation.extract_page_content(url)
                    return {"page_content": result, "url": url}
                else:
                    return {"message": "浏览器任务已接收，请提供具体URL"}
        except Exception as e:
            logger.error(f"浏览器任务执行失败: {e}")
            return {"error": f"浏览器任务执行失败: {e}"}
        finally:
            # 关闭浏览器
            try:
                await self.browser_automation.close()
            except Exception as e:
                logger.warning(f"关闭浏览器时出错: {e}")
    
    async def _execute_custom_task(self, task: ComputeTask) -> Dict[str, Any]:
        """执行自定义任务"""
        return {
            "message": f"收到自定义任务: {task.description}",
            "task_type": "custom",
            "parameters": task.parameters
        }
    
    async def extract_and_save_website_info(self, url: str) -> Dict[str, Any]:
        """
        提取网站信息并保存到compute_agent_text.txt
        
        Args:
            url: 目标网站URL
            
        Returns:
            执行结果
        """
        if not self.browser_automation:
            raise RuntimeError("浏览器自动化模块未启用")
        
        try:
            # 确保浏览器已启动
            await self.browser_automation.start()
            
            # 导航到目标网站
            await self.browser_automation.navigate(url)
            
            # 等待页面加载完成
            await self.browser_automation.wait_for_load_state()
            
            # 提取页面内容
            page_content = await self.browser_automation.extract_dom()
            
            # 获取页面选项信息
            page_options = await self.browser_automation.get_page_options(url)
            
            # 提取更多详细信息
            detailed_info = await self._extract_detailed_page_info()
            
            # 保存到文件
            output_file = os.path.join(self.output_dir, "compute_agent_text.txt")
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"网站信息提取报告\n")
                f.write(f"=" * 60 + "\n")
                f.write(f"URL: {url}\n")
                f.write(f"提取时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}\n")
                f.write(f"状态: {'成功' if page_options.get('success') else '失败'}\n\n")
                
                # 1. 页面基本信息
                f.write(f"1. 页面基本信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('page_info'):
                    page_info = page_options['options']['page_info']
                    f.write(f"标题: {page_info.get('title', 'N/A')}\n")
                    f.write(f"描述: {page_info.get('description', 'N/A')}\n")
                    f.write(f"H1标题: {', '.join(page_info.get('h1_titles', []))}\n")
                f.write(f"\n")
                
                # 2. 链接信息
                f.write(f"2. 链接信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('links'):
                    links = page_options['options']['links']
                    f.write(f"总链接数: {len(links)}\n")
                    f.write(f"前20个链接:\n")
                    for i, link in enumerate(links[:20], 1):
                        link_text = link.get('text', 'N/A').strip()
                        link_href = link.get('href', 'N/A')
                        if link_text and link_text != 'N/A':
                            f.write(f"  {i:2d}. {link_text} -> {link_href}\n")
                f.write(f"\n")
                
                # 3. 按钮信息
                f.write(f"3. 按钮信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('buttons'):
                    buttons = page_options['options']['buttons']
                    f.write(f"总按钮数: {len(buttons)}\n")
                    f.write(f"按钮列表:\n")
                    for i, button in enumerate(buttons[:15], 1):
                        button_text = button.get('text', 'N/A').strip()
                        button_type = button.get('type', 'N/A')
                        if button_text and button_text != 'N/A':
                            f.write(f"  {i:2d}. {button_text} (类型: {button_type})\n")
                f.write(f"\n")
                
                # 4. 表单信息
                f.write(f"4. 表单信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('forms'):
                    forms = page_options['options']['forms']
                    f.write(f"总表单数: {len(forms)}\n")
                    for i, form in enumerate(forms[:10], 1):
                        f.write(f"表单 {i}:\n")
                        f.write(f"  方法: {form.get('method', 'N/A')}\n")
                        f.write(f"  动作: {form.get('action', 'N/A')}\n")
                        if form.get('fields'):
                            f.write(f"  字段: {', '.join([field.get('name', 'N/A') for field in form['fields'][:10]])}\n")
                        f.write(f"\n")
                f.write(f"\n")
                
                # 5. 下拉菜单信息
                f.write(f"5. 下拉菜单信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('select_options'):
                    selects = page_options['options']['select_options']
                    f.write(f"总下拉菜单数: {len(selects)}\n")
                    for i, select in enumerate(selects[:10], 1):
                        select_name = select.get('name', f'select_{i}')
                        options = select.get('options', [])
                        f.write(f"下拉菜单 {i} ({select_name}):\n")
                        for j, option in enumerate(options[:15], 1):
                            option_text = option.get('text', 'N/A')
                            if option_text and option_text != 'N/A':
                                f.write(f"  {j:2d}. {option_text}\n")
                        f.write(f"\n")
                f.write(f"\n")
                
                # 6. 导航菜单信息
                f.write(f"6. 导航菜单信息\n")
                f.write(f"-" * 30 + "\n")
                if page_options.get('success') and page_options.get('options', {}).get('navigation'):
                    nav_items = page_options['options']['navigation']
                    f.write(f"导航菜单项数: {len(nav_items)}\n")
                    for i, nav in enumerate(nav_items[:15], 1):
                        nav_text = nav.get('text', 'N/A').strip()
                        nav_href = nav.get('href', 'N/A')
                        if nav_text and nav_text != 'N/A':
                            f.write(f"  {i:2d}. {nav_text} -> {nav_href}\n")
                f.write(f"\n")
                
                # 7. 页面内容摘要
                f.write(f"7. 页面内容摘要\n")
                f.write(f"-" * 30 + "\n")
                if page_content:
                    text_content = page_content.get('text_content', '')
                    if text_content:
                        f.write(f"文本内容长度: {len(text_content)} 字符\n")
                        f.write(f"文本内容预览 (前500字符):\n")
                        f.write(f"{text_content[:500]}...\n\n")
                    
                    # 图片信息
                    images = page_content.get('images', [])
                    if images:
                        f.write(f"图片数量: {len(images)}\n")
                        f.write(f"前10个图片:\n")
                        for i, img in enumerate(images[:10], 1):
                            img_src = img.get('src', 'N/A')
                            img_alt = img.get('alt', 'N/A')
                            f.write(f"  {i:2d}. {img_alt} -> {img_src}\n")
                        f.write(f"\n")
                
                # 8. 详细信息
                f.write(f"8. 详细信息\n")
                f.write(f"-" * 30 + "\n")
                if detailed_info:
                    f.write(f"页面标题数量: {len(detailed_info.get('titles', []))}\n")
                    f.write(f"页面段落数量: {len(detailed_info.get('paragraphs', []))}\n")
                    f.write(f"页面列表数量: {len(detailed_info.get('lists', []))}\n")
                    f.write(f"页面表格数量: {len(detailed_info.get('tables', []))}\n")
                    f.write(f"页面输入框数量: {len(detailed_info.get('inputs', []))}\n")
                    f.write(f"页面文本区域数量: {len(detailed_info.get('textareas', []))}\n")
                    f.write(f"\n")
                
                # 9. 执行统计
                f.write(f"9. 执行统计\n")
                f.write(f"-" * 30 + "\n")
                f.write(f"提取时间: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())}\n")
                f.write(f"处理状态: 完成\n")
                f.write(f"文件保存位置: {output_file}\n")
                f.write(f"文件大小: {os.path.getsize(output_file)} 字节\n")
            
            logger.info(f"网站信息已保存到: {output_file}")
            
            return {
                "success": True,
                "url": url,
                "page_content": page_content,
                "page_options": page_options,
                "detailed_info": detailed_info,
                "saved_file": output_file,
                "message": f"网站信息提取完成，已保存到: {output_file}"
            }
            
        except Exception as e:
            logger.error(f"提取网站信息失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e),
                "message": f"提取网站信息失败: {e}"
            }
        finally:
            # 关闭浏览器
            try:
                await self.browser_automation.close()
            except Exception as e:
                logger.warning(f"关闭浏览器时出错: {e}")
    
    async def _extract_detailed_page_info(self) -> Dict[str, Any]:
        """提取页面的详细信息"""
        try:
            detailed_info = {}
            
            # 提取标题
            detailed_info['titles'] = await self.browser_automation.page.evaluate("""
                () => {
                    const titles = [];
                    document.querySelectorAll('h1, h2, h3, h4, h5, h6').forEach(title => {
                        titles.push({
                            level: title.tagName.toLowerCase(),
                            text: title.textContent?.trim(),
                            id: title.id
                        });
                    });
                    return titles;
                }
            """)
            
            # 提取段落
            detailed_info['paragraphs'] = await self.browser_automation.page.evaluate("""
                () => {
                    const paragraphs = [];
                    document.querySelectorAll('p').forEach(p => {
                        paragraphs.push({
                            text: p.textContent?.trim(),
                            class: p.className
                        });
                    });
                    return paragraphs;
                }
            """)
            
            # 提取列表
            detailed_info['lists'] = await self.browser_automation.page.evaluate("""
                () => {
                    const lists = [];
                    document.querySelectorAll('ul, ol').forEach(list => {
                        const items = [];
                        list.querySelectorAll('li').forEach(item => {
                            items.push(item.textContent?.trim());
                        });
                        lists.push({
                            type: list.tagName.toLowerCase(),
                            items: items
                        });
                    });
                    return lists;
                }
            """)
            
            # 提取表格
            detailed_info['tables'] = await self.browser_automation.page.evaluate("""
                () => {
                    const tables = [];
                    document.querySelectorAll('table').forEach(table => {
                        const rows = [];
                        table.querySelectorAll('tr').forEach(row => {
                            const cells = [];
                            row.querySelectorAll('td, th').forEach(cell => {
                                cells.push(cell.textContent?.trim());
                            });
                            rows.push(cells);
                        });
                        tables.push({
                            rows: rows,
                            class: table.className
                        });
                    });
                    return tables;
                }
            """)
            
            # 提取输入框
            detailed_info['inputs'] = await self.browser_automation.page.evaluate("""
                () => {
                    const inputs = [];
                    document.querySelectorAll('input').forEach(input => {
                        inputs.push({
                            type: input.type,
                            name: input.name,
                            placeholder: input.placeholder,
                            value: input.value,
                            required: input.required
                        });
                    });
                    return inputs;
                }
            """)
            
            # 提取文本区域
            detailed_info['textareas'] = await self.browser_automation.page.evaluate("""
                () => {
                    const textareas = [];
                    document.querySelectorAll('textarea').forEach(textarea => {
                        textareas.push({
                            name: textarea.name,
                            placeholder: textarea.placeholder,
                            value: textarea.value,
                            rows: textarea.rows,
                            cols: textarea.cols
                        });
                    });
                    return textareas;
                }
            """)
            
            return detailed_info
            
        except Exception as e:
            logger.error(f"提取详细信息失败: {e}")
            return {}
    
    def _extract_path_from_content(self, content: str) -> str:
        """从内容中提取路径"""
        # 简单的路径提取逻辑，可以根据需要改进
        import re
        path_pattern = r'[A-Za-z]:\\[^\s]+|/[^\s]+'
        match = re.search(path_pattern, content)
        return match.group() if match else "."
    
    def _extract_search_pattern(self, content: str) -> str:
        """从内容中提取搜索模式"""
        # 简单的搜索模式提取
        words = content.split()
        for i, word in enumerate(words):
            if word == '搜索' and i + 1 < len(words):
                return words[i + 1]
        return "*"
    
    def _extract_host_from_content(self, content: str) -> str:
        """从内容中提取主机地址"""
        import re
        host_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b|\b[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b'
        match = re.search(host_pattern, content)
        return match.group() if match else "localhost"
    
    def _extract_url_from_content(self, content: str) -> str:
        """从内容中提取URL"""
        import re
        url_pattern = r'https?://[^\s]+'
        match = re.search(url_pattern, content)
        return match.group() if match else "https://www.google.com"
    
    async def _task_processing_loop(self):
        """任务处理循环"""
        while self.is_running:
            try:
                if self.task_queue:
                    # 按优先级排序
                    self.task_queue.sort(key=lambda x: (-x.priority, x.created_at))
                    task = self.task_queue.pop(0)
                    
                    # 执行任务
                    result = await self._execute_task(task)
                    self.completed_tasks[task.task_id] = result
                    
                    logger.info(f"任务完成: {task.task_id}")
                
                await asyncio.sleep(1)  # 等待1秒
                
            except Exception as e:
                logger.error(f"任务处理循环出错: {e}")
                await asyncio.sleep(5)
    
    async def _requirement_listening_loop(self):
        """需求监听循环"""
        while self.is_running:
            try:
                # 从phone_agent获取新需求
                requirements = await self.api_client.get_pending_requirements()
                
                for requirement in requirements:
                    await self.process_requirement(requirement)
                
                await asyncio.sleep(5)  # 每5秒检查一次
                
            except Exception as e:
                logger.error(f"需求监听循环出错: {e}")
                await asyncio.sleep(10)
    
    def get_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        return {
            "is_running": self.is_running,
            "queue_size": len(self.task_queue),
            "completed_tasks": len(self.completed_tasks),
            "modules": {
                "system_ops": self.system_ops is not None,
                "browser_automation": self.browser_automation is not None,
                "file_ops": True,
                "network_ops": True
            }
        }
    
    def save_results(self, filename: str = None):
        """保存结果到文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"compute_results_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        results = {
            "timestamp": time.time(),
            "status": self.get_status(),
            "completed_tasks": {
                task_id: asdict(result) for task_id, result in self.completed_tasks.items()
            }
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        logger.info(f"结果已保存到: {filepath}")


async def main():
    """主函数"""
    # 创建计算代理实例
    agent = ComputeAgentMain(
        phone_agent_url="http://localhost:8000",
        output_dir="outputs",
        enable_browser=True,
        enable_system_ops=True
    )
    
    try:
        # 启动代理
        await agent.start()
        
        # 保持运行
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭...")
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main()) 