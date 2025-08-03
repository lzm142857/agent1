"""
系统操作模块
提供各种系统级操作功能
"""

import os
import sys
import platform
import subprocess
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import asyncio
import time
import shutil
import glob

logger = logging.getLogger(__name__)


class SystemOperations:
    """系统操作类"""
    
    def __init__(self):
        self.system = platform.system().lower()
        self.is_windows = self.system == "windows"
        self.is_linux = self.system == "linux"
        self.is_macos = self.system == "darwin"
        
    def get_system_info(self) -> Dict[str, Any]:
        """获取系统信息"""
        try:
            info = {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": sys.version,
                "cpu_count": os.cpu_count(),
                "disk_usage": self._get_disk_usage()
            }
            return info
        except Exception as e:
            logger.error(f"获取系统信息失败: {e}")
            return {"error": str(e)}
    
    def _get_disk_usage(self) -> Dict[str, Any]:
        """获取磁盘使用情况"""
        try:
            disk_usage = {}
            if self.is_windows:
                # Windows 下使用 shutil.disk_usage
                for drive in ['C:', 'D:', 'E:', 'F:']:
                    try:
                        if os.path.exists(drive):
                            usage = shutil.disk_usage(drive)
                            disk_usage[drive] = {
                                "total": usage.total,
                                "used": usage.used,
                                "free": usage.free,
                                "percent": (usage.used / usage.total) * 100
                            }
                    except (OSError, PermissionError):
                        continue
            else:
                # Linux/Mac 下使用 shutil.disk_usage
                try:
                    usage = shutil.disk_usage('/')
                    disk_usage['/'] = {
                        "total": usage.total,
                        "used": usage.used,
                        "free": usage.free,
                        "percent": (usage.used / usage.total) * 100
                    }
                except (OSError, PermissionError):
                    pass
            return disk_usage
        except Exception as e:
            logger.error(f"获取磁盘使用情况失败: {e}")
            return {}
    
    def get_process_list(self) -> List[Dict[str, Any]]:
        """获取进程列表"""
        try:
            processes = []
            if self.is_windows:
                # Windows 下使用 tasklist 命令
                result = self.execute_command("tasklist /FO CSV /NH")
                if result["success"]:
                    for line in result["stdout"].strip().split('\n'):
                        if line.strip():
                            parts = line.strip('"').split('","')
                            if len(parts) >= 2:
                                processes.append({
                                    "name": parts[0],
                                    "pid": parts[1],
                                    "cpu_percent": 0,  # 无法获取CPU使用率
                                    "memory_percent": 0  # 无法获取内存使用率
                                })
            else:
                # Linux/Mac 下使用 ps 命令
                result = self.execute_command("ps aux")
                if result["success"]:
                    lines = result["stdout"].strip().split('\n')[1:]  # 跳过标题行
                    for line in lines:
                        parts = line.split()
                        if len(parts) >= 2:
                            processes.append({
                                "name": parts[10] if len(parts) > 10 else parts[0],
                                "pid": parts[1],
                                "cpu_percent": float(parts[2]) if len(parts) > 2 else 0,
                                "memory_percent": float(parts[3]) if len(parts) > 3 else 0
                            })
            return processes[:20]  # 返回前20个进程
        except Exception as e:
            logger.error(f"获取进程列表失败: {e}")
            return []
    
    def kill_process(self, pid: int) -> bool:
        """终止进程"""
        try:
            if self.is_windows:
                result = self.execute_command(f"taskkill /PID {pid} /F")
            else:
                result = self.execute_command(f"kill -9 {pid}")
            
            if result["success"]:
                logger.info(f"成功终止进程 {pid}")
                return True
            else:
                logger.error(f"终止进程 {pid} 失败: {result.get('stderr', '未知错误')}")
                return False
        except Exception as e:
            logger.error(f"终止进程 {pid} 失败: {e}")
            return False
    
    def execute_command(self, command: str, timeout: int = 30) -> Dict[str, Any]:
        """执行系统命令"""
        try:
            if self.is_windows:
                # Windows下使用cmd
                process = subprocess.Popen(
                    command,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            else:
                # Linux/Mac下使用bash
                process = subprocess.Popen(
                    command,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
            
            stdout, stderr = process.communicate(timeout=timeout)
            
            return {
                "success": process.returncode == 0,
                "return_code": process.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "command": command
            }
        except subprocess.TimeoutExpired:
            process.kill()
            return {
                "success": False,
                "error": "命令执行超时",
                "command": command
            }
        except Exception as e:
            logger.error(f"执行命令失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "command": command
            }
    
    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """获取文件信息"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            stat = path.stat()
            return {
                "exists": True,
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "is_file": path.is_file(),
                "is_dir": path.is_dir(),
                "permissions": oct(stat.st_mode)[-3:]
            }
        except Exception as e:
            logger.error(f"获取文件信息失败: {e}")
            return {"error": str(e)}
    
    def create_directory(self, dir_path: str) -> bool:
        """创建目录"""
        try:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
            logger.info(f"成功创建目录: {dir_path}")
            return True
        except Exception as e:
            logger.error(f"创建目录失败: {e}")
            return False
    
    def delete_file(self, file_path: str) -> bool:
        """删除文件"""
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                logger.info(f"成功删除文件: {file_path}")
                return True
            else:
                logger.warning(f"文件不存在: {file_path}")
                return False
        except Exception as e:
            logger.error(f"删除文件失败: {e}")
            return False
    
    def copy_file(self, src: str, dst: str) -> bool:
        """复制文件"""
        try:
            shutil.copy2(src, dst)
            logger.info(f"成功复制文件: {src} -> {dst}")
            return True
        except Exception as e:
            logger.error(f"复制文件失败: {e}")
            return False
    
    def move_file(self, src: str, dst: str) -> bool:
        """移动文件"""
        try:
            shutil.move(src, dst)
            logger.info(f"成功移动文件: {src} -> {dst}")
            return True
        except Exception as e:
            logger.error(f"移动文件失败: {e}")
            return False
    
    def get_environment_variables(self) -> Dict[str, str]:
        """获取环境变量"""
        try:
            return dict(os.environ)
        except Exception as e:
            logger.error(f"获取环境变量失败: {e}")
            return {}
    
    def set_environment_variable(self, name: str, value: str) -> bool:
        """设置环境变量"""
        try:
            os.environ[name] = value
            logger.info(f"成功设置环境变量: {name}={value}")
            return True
        except Exception as e:
            logger.error(f"设置环境变量失败: {e}")
            return False
    
    def get_network_connections(self) -> List[Dict[str, Any]]:
        """获取网络连接"""
        try:
            connections = []
            if self.is_windows:
                # Windows 下使用 netstat 命令
                result = self.execute_command("netstat -an")
                if result["success"]:
                    lines = result["stdout"].strip().split('\n')[4:]  # 跳过标题行
                    for line in lines:
                        parts = line.split()
                        if len(parts) >= 4:
                            connections.append({
                                "protocol": parts[0],
                                "local_address": parts[1],
                                "foreign_address": parts[2],
                                "state": parts[3] if len(parts) > 3 else "UNKNOWN"
                            })
            else:
                # Linux/Mac 下使用 netstat 命令
                result = self.execute_command("netstat -tuln")
                if result["success"]:
                    lines = result["stdout"].strip().split('\n')[2:]  # 跳过标题行
                    for line in lines:
                        parts = line.split()
                        if len(parts) >= 4:
                            connections.append({
                                "protocol": parts[0],
                                "local_address": parts[3],
                                "foreign_address": parts[4] if len(parts) > 4 else "",
                                "state": "LISTEN"
                            })
            return connections
        except Exception as e:
            logger.error(f"获取网络连接失败: {e}")
            return []
    
    def get_system_uptime(self) -> float:
        """获取系统运行时间"""
        try:
            if self.is_windows:
                # Windows 下使用 wmic 命令
                result = self.execute_command("wmic os get LastBootUpTime /value")
                if result["success"]:
                    for line in result["stdout"].split('\n'):
                        if "LastBootUpTime=" in line:
                            boot_time_str = line.split('=')[1].strip()
                            # 解析 Windows 时间格式
                            import datetime
                            boot_time = datetime.datetime.strptime(boot_time_str, "%Y%m%d%H%M%S.%f%z")
                            return (datetime.datetime.now() - boot_time.replace(tzinfo=None)).total_seconds()
            else:
                # Linux/Mac 下使用 uptime 命令
                result = self.execute_command("uptime -s")
                if result["success"]:
                    boot_time_str = result["stdout"].strip()
                    import datetime
                    boot_time = datetime.datetime.strptime(boot_time_str, "%Y-%m-%d %H:%M:%S")
                    return (datetime.datetime.now() - boot_time).total_seconds()
            return 0.0
        except Exception as e:
            logger.error(f"获取系统运行时间失败: {e}")
            return 0.0
    
    def get_cpu_usage(self) -> float:
        """获取CPU使用率"""
        try:
            if self.is_windows:
                # Windows 下使用 wmic 命令
                result = self.execute_command("wmic cpu get loadpercentage /value")
                if result["success"]:
                    for line in result["stdout"].split('\n'):
                        if "LoadPercentage=" in line:
                            return float(line.split('=')[1].strip())
            else:
                # Linux/Mac 下使用 top 命令
                result = self.execute_command("top -l 1 | grep 'CPU usage'")
                if result["success"]:
                    # 解析 top 输出中的 CPU 使用率
                    output = result["stdout"]
                    import re
                    match = re.search(r'(\d+\.?\d*)%', output)
                    if match:
                        return float(match.group(1))
            return 0.0
        except Exception as e:
            logger.error(f"获取CPU使用率失败: {e}")
            return 0.0
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """获取内存使用情况"""
        try:
            if self.is_windows:
                # Windows 下使用 wmic 命令
                result = self.execute_command("wmic computersystem get TotalPhysicalMemory /value")
                total_memory = 0
                if result["success"]:
                    for line in result["stdout"].split('\n'):
                        if "TotalPhysicalMemory=" in line:
                            total_memory = int(line.split('=')[1].strip())
                            break
                
                result = self.execute_command("wmic OS get FreePhysicalMemory /value")
                free_memory = 0
                if result["success"]:
                    for line in result["stdout"].split('\n'):
                        if "FreePhysicalMemory=" in line:
                            free_memory = int(line.split('=')[1].strip()) * 1024  # KB to bytes
                            break
                
                used_memory = total_memory - free_memory
                percent = (used_memory / total_memory) * 100 if total_memory > 0 else 0
                
                return {
                    "total": total_memory,
                    "available": free_memory,
                    "used": used_memory,
                    "free": free_memory,
                    "percent": percent
                }
            else:
                # Linux/Mac 下使用 free 命令
                result = self.execute_command("free -b")
                if result["success"]:
                    lines = result["stdout"].strip().split('\n')
                    if len(lines) >= 2:
                        parts = lines[1].split()
                        if len(parts) >= 4:
                            total = int(parts[1])
                            used = int(parts[2])
                            free = int(parts[3])
                            percent = (used / total) * 100 if total > 0 else 0
                            
                            return {
                                "total": total,
                                "available": free,
                                "used": used,
                                "free": free,
                                "percent": percent
                            }
            return {}
        except Exception as e:
            logger.error(f"获取内存使用情况失败: {e}")
            return {}
    
    def shutdown_system(self, timeout: int = 30) -> bool:
        """关机"""
        try:
            if self.is_windows:
                os.system(f"shutdown /s /t {timeout}")
            else:
                os.system(f"shutdown -h {timeout}")
            logger.info(f"系统将在 {timeout} 秒后关机")
            return True
        except Exception as e:
            logger.error(f"关机失败: {e}")
            return False
    
    def restart_system(self, timeout: int = 30) -> bool:
        """重启"""
        try:
            if self.is_windows:
                os.system(f"shutdown /r /t {timeout}")
            else:
                os.system(f"shutdown -r {timeout}")
            logger.info(f"系统将在 {timeout} 秒后重启")
            return True
        except Exception as e:
            logger.error(f"重启失败: {e}")
            return False
    
    def cancel_shutdown(self) -> bool:
        """取消关机/重启"""
        try:
            if self.is_windows:
                os.system("shutdown /a")
            else:
                os.system("shutdown -c")
            logger.info("已取消关机/重启")
            return True
        except Exception as e:
            logger.error(f"取消关机/重启失败: {e}")
            return False 