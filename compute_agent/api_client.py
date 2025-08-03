"""
API客户端模块
提供与phone_agent的API通信功能
"""

import requests
import json
import logging
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
import time

logger = logging.getLogger(__name__)


class PhoneAgentAPIClient:
    """Phone Agent API客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'ComputeAgent/1.0'
        })
    
    def _make_request(self, method: str, endpoint: str, data: Any = None, 
                     params: Dict[str, Any] = None) -> Dict[str, Any]:
        """发送HTTP请求"""
        try:
            url = f"{self.base_url}{endpoint}"
            
            if method.upper() == 'GET':
                response = self.session.get(url, params=params, timeout=self.timeout)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data, params=params, timeout=self.timeout)
            elif method.upper() == 'PUT':
                response = self.session.put(url, json=data, params=params, timeout=self.timeout)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url, params=params, timeout=self.timeout)
            else:
                return {"error": f"不支持的HTTP方法: {method}"}
            
            response.raise_for_status()
            
            try:
                return response.json()
            except json.JSONDecodeError:
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "content": response.text
                }
                
        except requests.exceptions.Timeout:
            return {"error": "请求超时"}
        except requests.exceptions.ConnectionError:
            return {"error": "连接错误"}
        except requests.exceptions.HTTPError as e:
            return {"error": f"HTTP错误: {e}"}
        except Exception as e:
            logger.error(f"API请求失败: {e}")
            return {"error": str(e)}
    
    async def _make_async_request(self, method: str, endpoint: str, data: Any = None,
                                params: Dict[str, Any] = None) -> Dict[str, Any]:
        """发送异步HTTP请求"""
        try:
            url = f"{self.base_url}{endpoint}"
            
            async with aiohttp.ClientSession() as session:
                if method.upper() == 'GET':
                    async with session.get(url, params=params, timeout=self.timeout) as response:
                        response.raise_for_status()
                        content = await response.text()
                elif method.upper() == 'POST':
                    async with session.post(url, json=data, params=params, timeout=self.timeout) as response:
                        response.raise_for_status()
                        content = await response.text()
                elif method.upper() == 'PUT':
                    async with session.put(url, json=data, params=params, timeout=self.timeout) as response:
                        response.raise_for_status()
                        content = await response.text()
                elif method.upper() == 'DELETE':
                    async with session.delete(url, params=params, timeout=self.timeout) as response:
                        response.raise_for_status()
                        content = await response.text()
                else:
                    return {"error": f"不支持的HTTP方法: {method}"}
                
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    return {
                        "success": True,
                        "status_code": response.status,
                        "content": content
                    }
                    
        except asyncio.TimeoutError:
            return {"error": "请求超时"}
        except aiohttp.ClientError as e:
            return {"error": f"连接错误: {e}"}
        except Exception as e:
            logger.error(f"异步API请求失败: {e}")
            return {"error": str(e)}
    
    def get_status(self) -> Dict[str, Any]:
        """获取Phone Agent状态"""
        return self._make_request('GET', '/status')
    
    def get_thinking_history(self, limit: int = 10) -> Dict[str, Any]:
        """获取思考历史"""
        params = {'limit': limit}
        return self._make_request('GET', '/thinking/history', params=params)
    
    def get_thinking_context(self, session_id: str = None) -> Dict[str, Any]:
        """获取思考上下文"""
        params = {}
        if session_id:
            params['session_id'] = session_id
        return self._make_request('GET', '/thinking/context', params=params)
    
    def process_text(self, text: str, user_id: str = "default_user") -> Dict[str, Any]:
        """处理文本输入"""
        data = {
            "text": text,
            "user_id": user_id
        }
        return self._make_request('POST', '/process/text', data=data)
    
    def process_voice_file(self, file_path: str, user_id: str = "default_user") -> Dict[str, Any]:
        """处理语音文件"""
        try:
            if not Path(file_path).exists():
                return {"error": "文件不存在"}
            
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {'user_id': user_id}
                
                url = f"{self.base_url}/process/voice"
                response = self.session.post(url, files=files, data=data, timeout=self.timeout)
                response.raise_for_status()
                
                return response.json()
                
        except Exception as e:
            logger.error(f"处理语音文件失败: {e}")
            return {"error": str(e)}
    
    def get_requirements(self, session_id: str = None) -> Dict[str, Any]:
        """获取需求列表"""
        params = {}
        if session_id:
            params['session_id'] = session_id
        return self._make_request('GET', '/requirements', params=params)
    
    def submit_result(self, task_id: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """提交任务结果"""
        data = {
            "task_id": task_id,
            "result": result,
            "timestamp": time.time()
        }
        return self._make_request('POST', '/submit-result', data=data)
    
    def get_config(self) -> Dict[str, Any]:
        """获取配置信息"""
        return self._make_request('GET', '/config')
    
    def update_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """更新配置信息"""
        return self._make_request('PUT', '/config', data=config)
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return self._make_request('GET', '/health')
    
    def get_logs(self, level: str = "INFO", limit: int = 100) -> Dict[str, Any]:
        """获取日志"""
        params = {
            'level': level,
            'limit': limit
        }
        return self._make_request('GET', '/logs', params=params)
    
    def clear_logs(self) -> Dict[str, Any]:
        """清除日志"""
        return self._make_request('DELETE', '/logs')
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取指标"""
        return self._make_request('GET', '/metrics')
    
    def restart_service(self) -> Dict[str, Any]:
        """重启服务"""
        return self._make_request('POST', '/restart')
    
    def shutdown_service(self) -> Dict[str, Any]:
        """关闭服务"""
        return self._make_request('POST', '/shutdown')
    
    # 异步方法
    async def async_get_status(self) -> Dict[str, Any]:
        """异步获取状态"""
        return await self._make_async_request('GET', '/status')
    
    async def async_process_text(self, text: str, user_id: str = "default_user") -> Dict[str, Any]:
        """异步处理文本"""
        data = {
            "text": text,
            "user_id": user_id
        }
        return await self._make_async_request('POST', '/process/text', data=data)
    
    async def async_get_thinking_history(self, limit: int = 10) -> Dict[str, Any]:
        """异步获取思考历史"""
        params = {'limit': limit}
        return await self._make_async_request('GET', '/thinking/history', params=params)
    
    async def async_submit_result(self, task_id: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """异步提交结果"""
        data = {
            "task_id": task_id,
            "result": result,
            "timestamp": time.time()
        }
        return await self._make_async_request('POST', '/submit-result', data=data)
    
    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        try:
            result = self.health_check()
            if "error" not in result:
                return {
                    "success": True,
                    "message": "连接正常",
                    "response": result
                }
            else:
                return {
                    "success": False,
                    "message": "连接失败",
                    "error": result["error"]
                }
        except Exception as e:
            return {
                "success": False,
                "message": "连接测试失败",
                "error": str(e)
            }
    
    def get_api_info(self) -> Dict[str, Any]:
        """获取API信息"""
        try:
            # 尝试获取API文档或版本信息
            result = self._make_request('GET', '/api/info')
            if "error" in result:
                # 如果没有专门的API信息端点，返回基本信息
                return {
                    "base_url": self.base_url,
                    "timeout": self.timeout,
                    "available_endpoints": [
                        "/status",
                        "/health",
                        "/process/text",
                        "/process/voice",
                        "/thinking/history",
                        "/thinking/context",
                        "/requirements",
                        "/submit-result",
                        "/config",
                        "/logs",
                        "/metrics"
                    ]
                }
            return result
        except Exception as e:
            return {
                "error": f"获取API信息失败: {e}",
                "base_url": self.base_url
            }
    
    def batch_process_texts(self, texts: List[str], user_id: str = "default_user") -> List[Dict[str, Any]]:
        """批量处理文本"""
        results = []
        for text in texts:
            result = self.process_text(text, user_id)
            results.append({
                "text": text,
                "result": result
            })
        return results
    
    async def async_batch_process_texts(self, texts: List[str], user_id: str = "default_user") -> List[Dict[str, Any]]:
        """异步批量处理文本"""
        tasks = []
        for text in texts:
            task = self.async_process_text(text, user_id)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    "text": texts[i],
                    "result": {"error": str(result)}
                })
            else:
                processed_results.append({
                    "text": texts[i],
                    "result": result
                })
        
        return processed_results
    
    def close(self):
        """关闭客户端"""
        if hasattr(self, 'session'):
            self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close() 