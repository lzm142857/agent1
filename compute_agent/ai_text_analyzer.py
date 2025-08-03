"""
AI文本分析模块
使用简单的规则和关键词匹配来理解自然语言指令
"""

import re
import logging
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class AITextAnalyzer:
    """AI文本分析器"""
    
    def __init__(self):
        # 定义关键词映射
        self.action_keywords = {
            # 浏览器操作
            'browser': {
                'open': ['打开', '访问', '浏览', '查看', '去', '上'],
                'screenshot': ['截图', '截屏', '拍照'],
                'extract': ['提取', '获取', '分析', '读取'],
                'options': ['选项', '菜单', '下拉', '按钮', '链接', '表单', '导航'],
                'extract_info': ['提取信息', '读取信息', '获取信息', '分析信息', '保存信息', '信息提取', '信息读取']
            },
            # 系统操作
            'system': {
                'shutdown': ['关机', '关闭电脑', '关闭系统'],
                'restart': ['重启', '重新启动', '重启电脑'],
                'sleep': ['睡眠', '休眠', '待机'],
                'info': ['系统信息', '电脑信息', '系统状态', '系统情况']
            },
            # 文件操作
            'file': {
                'list': ['查看文件', '列出文件', '显示文件', '文件列表'],
                'create': ['创建', '新建', '建立'],
                'delete': ['删除', '移除', '清除'],
                'search': ['搜索', '查找', '寻找']
            },
            # 网络操作
            'network': {
                'ping': ['ping', '测试连接', '连通性'],
                'speed': ['网速', '带宽', '网络速度'],
                'ip': ['ip地址', 'ip', '网络地址']
            }
        }
        
        # 网站映射
        self.website_mapping = {
            'github': 'https://github.com',
            'google': 'https://www.google.com',
            'baidu': 'https://www.baidu.com',
            'bing': 'https://www.bing.com',
            'youtube': 'https://www.youtube.com',
            'facebook': 'https://www.facebook.com',
            'twitter': 'https://twitter.com',
            'linkedin': 'https://www.linkedin.com',
            'stackoverflow': 'https://stackoverflow.com',
            'reddit': 'https://www.reddit.com',
            'wikipedia': 'https://www.wikipedia.org',
            'amazon': 'https://www.amazon.com',
            'taobao': 'https://www.taobao.com',
            'jd': 'https://www.jd.com',
            'qq': 'https://www.qq.com',
            'weibo': 'https://weibo.com',
            'zhihu': 'https://www.zhihu.com',
            'bilibili': 'https://www.bilibili.com',
            'douyin': 'https://www.douyin.com',
            'tiktok': 'https://www.tiktok.com'
        }
        
        # 文件类型映射
        self.file_type_mapping = {
            '文档': ['doc', 'docx', 'pdf', 'txt', 'rtf'],
            '图片': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg'],
            '视频': ['mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv'],
            '音频': ['mp3', 'wav', 'flac', 'aac', 'ogg'],
            '压缩包': ['zip', 'rar', '7z', 'tar', 'gz']
        }
    
    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        分析文本，理解用户意图
        
        Args:
            text: 用户输入的文本
            
        Returns:
            分析结果字典
        """
        text = text.lower().strip()
        
        # 初始化结果
        result = {
            'original_text': text,
            'action_type': 'unknown',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.0,
            'suggestions': []
        }
        
        # 1. 检测浏览器操作
        browser_result = self._analyze_browser_action(text)
        if browser_result['confidence'] > result['confidence']:
            result = browser_result
        
        # 2. 检测系统操作
        system_result = self._analyze_system_action(text)
        if system_result['confidence'] > result['confidence']:
            result = system_result
        
        # 3. 检测文件操作
        file_result = self._analyze_file_action(text)
        if file_result['confidence'] > result['confidence']:
            result = file_result
        
        # 4. 检测网络操作
        network_result = self._analyze_network_action(text)
        if network_result['confidence'] > result['confidence']:
            result = network_result
        
        # 5. 如果没有匹配到具体操作，尝试通用分析
        if result['confidence'] == 0:
            result = self._analyze_generic_action(text)
        
        return result
    
    def _analyze_browser_action(self, text: str) -> Dict[str, Any]:
        """分析浏览器相关操作"""
        result = {
            'action_type': 'browser',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.0
        }
        
        # 检测打开网站
        for keyword in self.action_keywords['browser']['open']:
            if keyword in text:
                result['action'] = 'open'
                result['confidence'] = 0.8
                
                # 提取网站名称
                website = self._extract_website(text)
                if website:
                    result['target'] = website
                    result['confidence'] = 0.9
                break
        
        # 检测截图
        for keyword in self.action_keywords['browser']['screenshot']:
            if keyword in text:
                result['action'] = 'screenshot'
                result['confidence'] = 0.8
                
                # 提取网站名称
                website = self._extract_website(text)
                if website:
                    result['target'] = website
                    result['confidence'] = 0.9
                break
        
        # 检测内容提取
        for keyword in self.action_keywords['browser']['extract']:
            if keyword in text:
                result['action'] = 'extract'
                result['confidence'] = 0.7
                
                # 提取网站名称
                website = self._extract_website(text)
                if website:
                    result['target'] = website
                    result['confidence'] = 0.8
                break
        
        # 检测选项获取
        for keyword in self.action_keywords['browser']['options']:
            if keyword in text:
                result['action'] = 'options'
                result['confidence'] = 0.8
                
                # 提取网站名称
                website = self._extract_website(text)
                if website:
                    result['target'] = website
                    result['confidence'] = 0.9
                break
        
        # 检测信息提取
        for keyword in self.action_keywords['browser']['extract_info']:
            if keyword in text:
                result['action'] = 'extract_info'
                result['confidence'] = 0.9
                
                # 提取网站名称
                website = self._extract_website(text)
                if website:
                    result['target'] = website
                    result['confidence'] = 0.95
                break
        
        return result
    
    def _analyze_system_action(self, text: str) -> Dict[str, Any]:
        """分析系统相关操作"""
        result = {
            'action_type': 'system',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.0
        }
        
        # 检测关机
        for keyword in self.action_keywords['system']['shutdown']:
            if keyword in text:
                result['action'] = 'shutdown'
                result['confidence'] = 0.9
                break
        
        # 检测重启
        for keyword in self.action_keywords['system']['restart']:
            if keyword in text:
                result['action'] = 'restart'
                result['confidence'] = 0.9
                break
        
        # 检测睡眠
        for keyword in self.action_keywords['system']['sleep']:
            if keyword in text:
                result['action'] = 'sleep'
                result['confidence'] = 0.9
                break
        
        # 检测系统信息
        for keyword in self.action_keywords['system']['info']:
            if keyword in text:
                result['action'] = 'info'
                result['confidence'] = 0.8
                break
        
        return result
    
    def _analyze_file_action(self, text: str) -> Dict[str, Any]:
        """分析文件相关操作"""
        result = {
            'action_type': 'file',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.0
        }
        
        # 检测文件列表
        for keyword in self.action_keywords['file']['list']:
            if keyword in text:
                result['action'] = 'list'
                result['confidence'] = 0.8
                break
        
        # 检测创建文件/文件夹
        for keyword in self.action_keywords['file']['create']:
            if keyword in text:
                result['action'] = 'create'
                result['confidence'] = 0.8
                
                # 提取文件类型
                file_type = self._extract_file_type(text)
                if file_type:
                    result['parameters']['file_type'] = file_type
                    result['confidence'] = 0.9
                break
        
        # 检测删除
        for keyword in self.action_keywords['file']['delete']:
            if keyword in text:
                result['action'] = 'delete'
                result['confidence'] = 0.8
                break
        
        # 检测搜索
        for keyword in self.action_keywords['file']['search']:
            if keyword in text:
                result['action'] = 'search'
                result['confidence'] = 0.8
                
                # 提取搜索模式
                pattern = self._extract_search_pattern(text)
                if pattern:
                    result['parameters']['pattern'] = pattern
                    result['confidence'] = 0.9
                break
        
        return result
    
    def _analyze_network_action(self, text: str) -> Dict[str, Any]:
        """分析网络相关操作"""
        result = {
            'action_type': 'network',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.0
        }
        
        # 检测ping
        for keyword in self.action_keywords['network']['ping']:
            if keyword in text:
                result['action'] = 'ping'
                result['confidence'] = 0.8
                
                # 提取主机地址
                host = self._extract_host(text)
                if host:
                    result['target'] = host
                    result['confidence'] = 0.9
                break
        
        # 检测网速测试
        for keyword in self.action_keywords['network']['speed']:
            if keyword in text:
                result['action'] = 'speed'
                result['confidence'] = 0.8
                break
        
        # 检测IP信息
        for keyword in self.action_keywords['network']['ip']:
            if keyword in text:
                result['action'] = 'ip'
                result['confidence'] = 0.8
                break
        
        return result
    
    def _analyze_generic_action(self, text: str) -> Dict[str, Any]:
        """通用分析，尝试理解未明确分类的操作"""
        result = {
            'action_type': 'custom',
            'action': 'unknown',
            'target': None,
            'parameters': {},
            'confidence': 0.3
        }
        
        # 检查是否包含URL
        url = self._extract_url(text)
        if url:
            result['action_type'] = 'browser'
            result['action'] = 'open'
            result['target'] = url
            result['confidence'] = 0.7
        
        # 检查是否包含IP地址
        ip = self._extract_ip(text)
        if ip:
            result['action_type'] = 'network'
            result['action'] = 'ping'
            result['target'] = ip
            result['confidence'] = 0.6
        
        return result
    
    def _extract_website(self, text: str) -> Optional[str]:
        """提取网站名称"""
        # 检查是否直接包含URL
        url = self._extract_url(text)
        if url:
            return url
        
        # 检查网站映射
        for name, url in self.website_mapping.items():
            if name in text:
                return url
        
        return None
    
    def _extract_url(self, text: str) -> Optional[str]:
        """提取URL"""
        url_pattern = r'https?://[^\s]+'
        match = re.search(url_pattern, text)
        return match.group() if match else None
    
    def _extract_ip(self, text: str) -> Optional[str]:
        """提取IP地址"""
        ip_pattern = r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
        match = re.search(ip_pattern, text)
        return match.group() if match else None
    
    def _extract_host(self, text: str) -> Optional[str]:
        """提取主机地址"""
        # 先检查IP地址
        ip = self._extract_ip(text)
        if ip:
            return ip
        
        # 再检查域名
        domain_pattern = r'\b[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b'
        match = re.search(domain_pattern, text)
        return match.group() if match else None
    
    def _extract_file_type(self, text: str) -> Optional[str]:
        """提取文件类型"""
        for type_name, extensions in self.file_type_mapping.items():
            if type_name in text:
                return type_name
        
        # 检查文件扩展名
        ext_pattern = r'\.([a-zA-Z0-9]+)'
        match = re.search(ext_pattern, text)
        if match:
            return match.group(1)
        
        return None
    
    def _extract_search_pattern(self, text: str) -> Optional[str]:
        """提取搜索模式"""
        # 简单的搜索模式提取
        words = text.split()
        for i, word in enumerate(words):
            if word in ['搜索', '查找', '寻找'] and i + 1 < len(words):
                return words[i + 1]
        
        # 检查通配符模式
        wildcard_pattern = r'\*[^\s]*'
        match = re.search(wildcard_pattern, text)
        return match.group() if match else None
    
    def get_suggestions(self, text: str) -> List[str]:
        """获取建议的操作"""
        suggestions = []
        
        # 基于文本内容提供建议
        if 'github' in text.lower():
            suggestions.append("打开GitHub网站")
            suggestions.append("访问GitHub")
        
        if 'google' in text.lower():
            suggestions.append("打开Google搜索")
            suggestions.append("访问Google")
        
        if '文件' in text:
            suggestions.append("查看当前目录文件")
            suggestions.append("搜索文件")
        
        if '网络' in text:
            suggestions.append("测试网络连接")
            suggestions.append("查看网络信息")
        
        return suggestions


# 便捷函数
def analyze_user_input(text: str) -> Dict[str, Any]:
    """
    分析用户输入，返回可执行的操作
    
    Args:
        text: 用户输入的文本
        
    Returns:
        分析结果
    """
    analyzer = AITextAnalyzer()
    return analyzer.analyze_text(text) 