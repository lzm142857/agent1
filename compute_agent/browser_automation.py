"""
浏览器自动化模块
基于 Playwright 实现浏览器操作，支持截图、DOM提取、元素交互等功能
"""

import asyncio
import playwright
import os
import time
import logging
from typing import Optional, Dict, List, Any, Union
from pathlib import Path
import json

logger = logging.getLogger(__name__)

try:
    from playwright.async_api import async_playwright, Browser, Page, ElementHandle
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("警告: Playwright 未安装，请运行 'pip install playwright' 并执行 'playwright install'")


class BrowserAutomation:
    """浏览器自动化类"""
    
    def __init__(self, headless: bool = True, slow_mo: int = 100):
        """
        初始化浏览器自动化
        
        Args:
            headless: 是否无头模式运行
            slow_mo: 操作间隔时间(毫秒)
        """
        self.headless = headless
        self.slow_mo = slow_mo
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
        
    async def start(self):
        """启动浏览器"""
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright 未安装，请先安装: pip install playwright")
            
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo
        )
        self.page = await self.browser.new_page()
        
        # 设置视口大小
        await self.page.set_viewport_size({"width": 1920, "height": 1080})
        
    async def close(self):
        """关闭浏览器"""
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
            
    async def navigate(self, url: str, wait_until: str = "networkidle"):
        """
        导航到指定URL
        
        Args:
            url: 目标URL
            wait_until: 等待条件 ("load", "domcontentloaded", "networkidle")
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.goto(url, wait_until=wait_until)
        
    async def take_screenshot(self, path: str = None, full_page: bool = True) -> str:
        """
        截取页面截图
        
        Args:
            path: 截图保存路径，如果为None则自动生成
            full_page: 是否截取完整页面
            
        Returns:
            截图文件路径
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        if path is None:
            timestamp = int(time.time())
            path = f"screenshot_{timestamp}.png"
            
        await self.page.screenshot(path=path, full_page=full_page)
        return path
        
    async def extract_dom(self, selector: str = None) -> Dict[str, Any]:
        """
        提取DOM元素信息
        
        Args:
            selector: CSS选择器，如果为None则提取整个页面
            
        Returns:
            DOM信息字典
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        if selector:
            # 提取特定元素
            element = await self.page.query_selector(selector)
            if not element:
                return {"error": f"未找到元素: {selector}"}
                
            return await self._extract_element_info(element)
        else:
            # 提取整个页面
            return await self._extract_page_info()
            
    async def _extract_element_info(self, element: ElementHandle) -> Dict[str, Any]:
        """提取单个元素信息"""
        info = {}
        
        # 基本信息
        info["tag_name"] = await element.evaluate("el => el.tagName.toLowerCase()")
        info["text_content"] = await element.evaluate("el => el.textContent?.trim()")
        info["inner_html"] = await element.evaluate("el => el.innerHTML")
        
        # 属性
        info["attributes"] = await element.evaluate("""
            el => {
                const attrs = {};
                for (let attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }
                return attrs;
            }
        """)
        
        # 位置和大小
        bounding_box = await element.bounding_box()
        if bounding_box:
            info["position"] = {
                "x": bounding_box["x"],
                "y": bounding_box["y"],
                "width": bounding_box["width"],
                "height": bounding_box["height"]
            }
            
        return info
        
    async def _extract_page_info(self) -> Dict[str, Any]:
        """提取整个页面信息"""
        info = {}
        
        # 页面基本信息
        info["title"] = await self.page.title()
        info["url"] = self.page.url
        
        # 页面内容
        info["text_content"] = await self.page.evaluate("() => document.body.textContent?.trim()")
        
        # 所有链接
        info["links"] = await self.page.evaluate("""
            () => {
                const links = [];
                document.querySelectorAll('a').forEach(link => {
                    links.push({
                        text: link.textContent?.trim(),
                        href: link.href,
                        title: link.title
                    });
                });
                return links;
            }
        """)
        
        # 所有图片
        info["images"] = await self.page.evaluate("""
            () => {
                const images = [];
                document.querySelectorAll('img').forEach(img => {
                    images.push({
                        src: img.src,
                        alt: img.alt,
                        title: img.title,
                        width: img.width,
                        height: img.height
                    });
                });
                return images;
            }
        """)
        
        return info
        
    async def click_element(self, selector: str, wait_for: str = None):
        """
        点击元素
        
        Args:
            selector: CSS选择器
            wait_for: 点击后等待的条件
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.click(selector)
        
        if wait_for:
            await self.page.wait_for_selector(wait_for)
            
    async def fill_input(self, selector: str, value: str):
        """
        填充输入框
        
        Args:
            selector: CSS选择器
            value: 要输入的值
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.fill(selector, value)
        
    async def select_option(self, selector: str, value: str):
        """
        选择下拉框选项
        
        Args:
            selector: CSS选择器
            value: 选项值
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.select_option(selector, value)
        
    async def wait_for_element(self, selector: str, timeout: int = 30000):
        """
        等待元素出现
        
        Args:
            selector: CSS选择器
            timeout: 超时时间(毫秒)
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.wait_for_selector(selector, timeout=timeout)
        
    async def wait_for_text(self, text: str, timeout: int = 30000):
        """
        等待文本出现
        
        Args:
            text: 要等待的文本
            timeout: 超时时间(毫秒)
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.wait_for_function(f"document.body.textContent.includes('{text}')", timeout=timeout)
        
    async def scroll_to_element(self, selector: str):
        """
        滚动到指定元素
        
        Args:
            selector: CSS选择器
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.scroll_into_view_if_needed(selector)
        
    async def scroll_page(self, direction: str = "down", amount: int = 500):
        """
        滚动页面
        
        Args:
            direction: 滚动方向 ("up", "down", "left", "right")
            amount: 滚动距离(像素)
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        if direction == "down":
            await self.page.evaluate(f"window.scrollBy(0, {amount})")
        elif direction == "up":
            await self.page.evaluate(f"window.scrollBy(0, -{amount})")
        elif direction == "right":
            await self.page.evaluate(f"window.scrollBy({amount}, 0)")
        elif direction == "left":
            await self.page.evaluate(f"window.scrollBy(-{amount}, 0)")
            
    async def get_cookies(self) -> List[Dict[str, Any]]:
        """获取所有cookies"""
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        return await self.page.context.cookies()
        
    async def set_cookies(self, cookies: List[Dict[str, Any]]):
        """
        设置cookies
        
        Args:
            cookies: cookie列表
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.context.add_cookies(cookies)
        
    async def evaluate_script(self, script: str) -> Any:
        """
        执行JavaScript脚本
        
        Args:
            script: JavaScript代码
            
        Returns:
            脚本执行结果
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        return await self.page.evaluate(script)
        
    async def wait_for_load_state(self, state: str = "networkidle"):
        """
        等待页面加载状态
        
        Args:
            state: 加载状态 ("load", "domcontentloaded", "networkidle")
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.page.wait_for_load_state(state)
        
    async def extract_page_content(self, url: str) -> Dict[str, Any]:
        """
        提取页面内容（增强版）
        
        Args:
            url: 目标URL
            
        Returns:
            页面内容信息
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.navigate(url)
        return await self.extract_dom()
    
    async def get_page_options(self, url: str) -> Dict[str, Any]:
        """
        获取页面中的选项信息
        
        Args:
            url: 目标URL
            
        Returns:
            页面选项信息
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
        
        try:
            await self.navigate(url)
            
            # 等待页面加载
            await self.page.wait_for_load_state()
            
            # 提取各种选项信息
            options = {}
            
            # 1. 提取下拉菜单选项
            options['select_options'] = await self._extract_select_options()
            
            # 2. 提取链接选项
            options['links'] = await self._extract_link_options()
            
            # 3. 提取按钮选项
            options['buttons'] = await self._extract_button_options()
            
            # 4. 提取表单选项
            options['forms'] = await self._extract_form_options()
            
            # 5. 提取导航菜单
            options['navigation'] = await self._extract_navigation_options()
            
            # 6. 提取页面标题和描述
            options['page_info'] = await self._extract_page_basic_info()
            
            return {
                "success": True,
                "url": url,
                "options": options,
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"获取页面选项失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    async def _extract_select_options(self) -> List[Dict[str, Any]]:
        """提取下拉菜单选项"""
        try:
            selects = await self.page.query_selector_all('select')
            select_options = []
            
            for i, select in enumerate(selects):
                try:
                    # 获取select的基本信息
                    select_info = await self._extract_element_info(select)
                    
                    # 获取所有option
                    options = await select.query_selector_all('option')
                    option_list = []
                    
                    for option in options:
                        option_text = await option.text_content()
                        option_value = await option.get_attribute('value')
                        option_selected = await option.get_attribute('selected')
                        
                        option_list.append({
                            "text": option_text.strip() if option_text else "",
                            "value": option_value or "",
                            "selected": bool(option_selected)
                        })
                    
                    select_info['options'] = option_list
                    select_options.append(select_info)
                    
                except Exception as e:
                    logger.warning(f"提取select选项失败: {e}")
                    continue
            
            return select_options
            
        except Exception as e:
            logger.error(f"提取select选项失败: {e}")
            return []
    
    async def _extract_link_options(self) -> List[Dict[str, Any]]:
        """提取链接选项"""
        try:
            links = await self.page.query_selector_all('a[href]')
            link_options = []
            
            for link in links:
                try:
                    href = await link.get_attribute('href')
                    text = await link.text_content()
                    title = await link.get_attribute('title')
                    
                    if href and not href.startswith('#'):
                        link_options.append({
                            "text": text.strip() if text else "",
                            "href": href,
                            "title": title or "",
                            "type": "link"
                        })
                        
                except Exception as e:
                    continue
            
            return link_options
            
        except Exception as e:
            logger.error(f"提取链接选项失败: {e}")
            return []
    
    async def _extract_button_options(self) -> List[Dict[str, Any]]:
        """提取按钮选项"""
        try:
            buttons = await self.page.query_selector_all('button, input[type="button"], input[type="submit"]')
            button_options = []
            
            for button in buttons:
                try:
                    text = await button.text_content()
                    button_type = await button.get_attribute('type') or 'button'
                    value = await button.get_attribute('value')
                    disabled = await button.get_attribute('disabled')
                    
                    button_options.append({
                        "text": text.strip() if text else (value or ""),
                        "type": button_type,
                        "value": value or "",
                        "disabled": bool(disabled),
                        "element_type": "button"
                    })
                    
                except Exception as e:
                    continue
            
            return button_options
            
        except Exception as e:
            logger.error(f"提取按钮选项失败: {e}")
            return []
    
    async def _extract_form_options(self) -> List[Dict[str, Any]]:
        """提取表单选项"""
        try:
            forms = await self.page.query_selector_all('form')
            form_options = []
            
            for form in forms:
                try:
                    action = await form.get_attribute('action')
                    method = await form.get_attribute('method') or 'get'
                    
                    # 提取表单字段
                    inputs = await form.query_selector_all('input, textarea, select')
                    fields = []
                    
                    for input_elem in inputs:
                        try:
                            input_type = await input_elem.get_attribute('type') or 'text'
                            name = await input_elem.get_attribute('name')
                            placeholder = await input_elem.get_attribute('placeholder')
                            required = await input_elem.get_attribute('required')
                            
                            fields.append({
                                "type": input_type,
                                "name": name or "",
                                "placeholder": placeholder or "",
                                "required": bool(required)
                            })
                            
                        except Exception as e:
                            continue
                    
                    form_options.append({
                        "action": action or "",
                        "method": method,
                        "fields": fields
                    })
                    
                except Exception as e:
                    continue
            
            return form_options
            
        except Exception as e:
            logger.error(f"提取表单选项失败: {e}")
            return []
    
    async def _extract_navigation_options(self) -> List[Dict[str, Any]]:
        """提取导航菜单选项"""
        try:
            # 常见的导航选择器
            nav_selectors = [
                'nav a',
                '.nav a',
                '.navigation a',
                '.menu a',
                '.navbar a',
                'header a',
                '.header a'
            ]
            
            nav_options = []
            
            for selector in nav_selectors:
                try:
                    nav_links = await self.page.query_selector_all(selector)
                    
                    for link in nav_links:
                        try:
                            href = await link.get_attribute('href')
                            text = await link.text_content()
                            
                            if href and text and not href.startswith('#'):
                                nav_options.append({
                                    "text": text.strip(),
                                    "href": href,
                                    "type": "navigation"
                                })
                                
                        except Exception as e:
                            continue
                            
                except Exception as e:
                    continue
            
            return nav_options
            
        except Exception as e:
            logger.error(f"提取导航选项失败: {e}")
            return []
    
    async def _extract_page_basic_info(self) -> Dict[str, Any]:
        """提取页面基本信息"""
        try:
            title = await self.page.title()
            
            # 提取meta描述
            meta_description = await self.page.query_selector('meta[name="description"]')
            description = ""
            if meta_description:
                description = await meta_description.get_attribute('content') or ""
            
            # 提取h1标题
            h1_elements = await self.page.query_selector_all('h1')
            h1_titles = []
            for h1 in h1_elements:
                text = await h1.text_content()
                if text:
                    h1_titles.append(text.strip())
            
            return {
                "title": title,
                "description": description,
                "h1_titles": h1_titles,
                "url": self.page.url
            }
            
        except Exception as e:
            logger.error(f"提取页面基本信息失败: {e}")
            return {}
        
    async def quick_screenshot(self, url: str, output_path: str = None) -> str:
        """
        快速截图
        
        Args:
            url: 目标URL
            output_path: 输出路径，如果为None则自动生成
            
        Returns:
            截图文件路径
        """
        if not self.page:
            raise RuntimeError("浏览器未启动，请先调用 start() 方法")
            
        await self.navigate(url)
        return await self.take_screenshot(output_path)


# 便捷函数
async def quick_screenshot(url: str, output_path: str = None, headless: bool = True) -> str:
    """
    快速截图函数
    
    Args:
        url: 目标URL
        output_path: 输出路径
        headless: 是否无头模式
        
    Returns:
        截图文件路径
    """
    async with BrowserAutomation(headless=headless) as browser:
        await browser.navigate(url)
        return await browser.take_screenshot(output_path)


async def extract_page_content(url: str, headless: bool = True) -> Dict[str, Any]:
    """
    快速提取页面内容
    
    Args:
        url: 目标URL
        headless: 是否无头模式
        
    Returns:
        页面内容信息
    """
    async with BrowserAutomation(headless=headless) as browser:
        await browser.navigate(url)
        return await browser.extract_dom()



