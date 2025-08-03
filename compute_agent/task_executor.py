"""
任务执行器模块
负责协调和执行各种计算任务
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskContext:
    """任务上下文"""
    task_id: str
    user_id: str
    session_id: str
    parameters: Dict[str, Any]
    created_at: float
    timeout: int = 300  # 默认5分钟超时


class TaskExecutor:
    """任务执行器"""
    
    def __init__(self, max_concurrent_tasks: int = 5):
        """
        初始化任务执行器
        
        Args:
            max_concurrent_tasks: 最大并发任务数
        """
        self.max_concurrent_tasks = max_concurrent_tasks
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_results: Dict[str, Dict[str, Any]] = {}
        self.semaphore = asyncio.Semaphore(max_concurrent_tasks)
        
        # 注册的任务处理器
        self.task_handlers: Dict[str, Callable] = {}
        
        logger.info(f"任务执行器已初始化，最大并发数: {max_concurrent_tasks}")
    
    def register_handler(self, task_type: str, handler: Callable):
        """
        注册任务处理器
        
        Args:
            task_type: 任务类型
            handler: 处理函数
        """
        self.task_handlers[task_type] = handler
        logger.info(f"注册任务处理器: {task_type}")
    
    async def execute_task(self, task_type: str, context: TaskContext) -> Dict[str, Any]:
        """
        执行任务
        
        Args:
            task_type: 任务类型
            context: 任务上下文
            
        Returns:
            执行结果
        """
        if task_type not in self.task_handlers:
            raise ValueError(f"未找到任务类型 '{task_type}' 的处理器")
        
        async with self.semaphore:
            try:
                logger.info(f"开始执行任务: {context.task_id} ({task_type})")
                
                # 创建异步任务
                task = asyncio.create_task(
                    self._execute_with_timeout(task_type, context)
                )
                
                self.running_tasks[context.task_id] = task
                
                # 等待任务完成
                result = await task
                
                # 保存结果
                self.task_results[context.task_id] = result
                
                logger.info(f"任务完成: {context.task_id}")
                return result
                
            except asyncio.TimeoutError:
                error_msg = f"任务超时: {context.task_id}"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg,
                    "task_id": context.task_id
                }
            except Exception as e:
                error_msg = f"任务执行失败: {context.task_id} - {str(e)}"
                logger.error(error_msg)
                return {
                    "success": False,
                    "error": error_msg,
                    "task_id": context.task_id
                }
            finally:
                # 清理运行中的任务
                if context.task_id in self.running_tasks:
                    del self.running_tasks[context.task_id]
    
    async def _execute_with_timeout(self, task_type: str, context: TaskContext) -> Dict[str, Any]:
        """带超时的任务执行"""
        handler = self.task_handlers[task_type]
        
        # 执行任务，带超时控制
        result = await asyncio.wait_for(
            handler(context),
            timeout=context.timeout
        )
        
        return {
            "success": True,
            "result": result,
            "task_id": context.task_id,
            "execution_time": time.time() - context.created_at
        }
    
    async def cancel_task(self, task_id: str) -> bool:
        """
        取消任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            是否成功取消
        """
        if task_id in self.running_tasks:
            task = self.running_tasks[task_id]
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
            
            del self.running_tasks[task_id]
            logger.info(f"任务已取消: {task_id}")
            return True
        
        return False
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态信息
        """
        if task_id in self.running_tasks:
            task = self.running_tasks[task_id]
            return {
                "status": TaskStatus.RUNNING.value,
                "task_id": task_id,
                "running": not task.done()
            }
        elif task_id in self.task_results:
            result = self.task_results[task_id]
            return {
                "status": TaskStatus.COMPLETED.value if result.get("success") else TaskStatus.FAILED.value,
                "task_id": task_id,
                "result": result
            }
        
        return None
    
    def get_all_tasks(self) -> Dict[str, Any]:
        """获取所有任务信息"""
        return {
            "running_tasks": len(self.running_tasks),
            "completed_tasks": len(self.task_results),
            "max_concurrent": self.max_concurrent_tasks,
            "available_slots": self.semaphore._value
        }
    
    async def shutdown(self):
        """关闭任务执行器"""
        logger.info("正在关闭任务执行器...")
        
        # 取消所有运行中的任务
        for task_id, task in self.running_tasks.items():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self.running_tasks.clear()
        logger.info("任务执行器已关闭")


# 预定义的任务处理器
async def system_task_handler(context: TaskContext) -> Dict[str, Any]:
    """系统任务处理器"""
    # 这里会调用SystemOperations模块
    return {
        "type": "system",
        "message": f"系统任务: {context.parameters}",
        "timestamp": time.time()
    }


async def file_task_handler(context: TaskContext) -> Dict[str, Any]:
    """文件任务处理器"""
    # 这里会调用FileOperations模块
    return {
        "type": "file",
        "message": f"文件任务: {context.parameters}",
        "timestamp": time.time()
    }


async def network_task_handler(context: TaskContext) -> Dict[str, Any]:
    """网络任务处理器"""
    # 这里会调用NetworkOperations模块
    return {
        "type": "network",
        "message": f"网络任务: {context.parameters}",
        "timestamp": time.time()
    }


async def browser_task_handler(context: TaskContext) -> Dict[str, Any]:
    """浏览器任务处理器"""
    # 这里会调用BrowserAutomation模块
    return {
        "type": "browser",
        "message": f"浏览器任务: {context.parameters}",
        "timestamp": time.time()
    }


async def custom_task_handler(context: TaskContext) -> Dict[str, Any]:
    """自定义任务处理器"""
    return {
        "type": "custom",
        "message": f"自定义任务: {context.parameters}",
        "timestamp": time.time()
    } 