"""
文件操作模块
提供各种文件操作功能
"""

import os
import shutil
import json
import csv
import zipfile
import tarfile
import logging
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
import hashlib
import mimetypes
import time

logger = logging.getLogger(__name__)


class FileOperations:
    """文件操作类"""
    
    def __init__(self):
        self.supported_archives = {'.zip', '.tar', '.tar.gz', '.tar.bz2', '.rar', '.7z'}
        
    def list_directory(self, path: str, recursive: bool = False) -> List[Dict[str, Any]]:
        """列出目录内容"""
        try:
            dir_path = Path(path)
            if not dir_path.exists():
                return [{"error": "目录不存在"}]
            
            if not dir_path.is_dir():
                return [{"error": "路径不是目录"}]
            
            files = []
            if recursive:
                for item in dir_path.rglob('*'):
                    files.append(self._get_file_info(item))
            else:
                for item in dir_path.iterdir():
                    files.append(self._get_file_info(item))
            
            return files
        except Exception as e:
            logger.error(f"列出目录失败: {e}")
            return [{"error": str(e)}]
    
    def _get_file_info(self, path: Path) -> Dict[str, Any]:
        """获取文件信息"""
        try:
            stat = path.stat()
            return {
                "name": path.name,
                "path": str(path),
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "is_file": path.is_file(),
                "is_dir": path.is_dir(),
                "extension": path.suffix,
                "mime_type": mimetypes.guess_type(str(path))[0]
            }
        except Exception as e:
            return {
                "name": path.name,
                "path": str(path),
                "error": str(e)
            }
    
    def search_files(self, directory: str, pattern: str, recursive: bool = True) -> List[str]:
        """搜索文件"""
        try:
            dir_path = Path(directory)
            if not dir_path.exists():
                return []
            
            files = []
            if recursive:
                search_path = dir_path.rglob(pattern)
            else:
                search_path = dir_path.glob(pattern)
            
            for file_path in search_path:
                if file_path.is_file():
                    files.append(str(file_path))
            
            return files
        except Exception as e:
            logger.error(f"搜索文件失败: {e}")
            return []
    
    def read_text_file(self, file_path: str, encoding: str = 'utf-8') -> Dict[str, Any]:
        """读取文本文件"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            if not path.is_file():
                return {"error": "路径不是文件"}
            
            with open(path, 'r', encoding=encoding) as f:
                content = f.read()
            
            return {
                "success": True,
                "content": content,
                "size": len(content),
                "encoding": encoding
            }
        except UnicodeDecodeError:
            return {"error": "文件编码不支持"}
        except Exception as e:
            logger.error(f"读取文件失败: {e}")
            return {"error": str(e)}
    
    def write_text_file(self, file_path: str, content: str, encoding: str = 'utf-8') -> bool:
        """写入文本文件"""
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding=encoding) as f:
                f.write(content)
            
            logger.info(f"成功写入文件: {file_path}")
            return True
        except Exception as e:
            logger.error(f"写入文件失败: {e}")
            return False
    
    def read_json_file(self, file_path: str) -> Dict[str, Any]:
        """读取JSON文件"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return {
                "success": True,
                "data": data
            }
        except json.JSONDecodeError as e:
            return {"error": f"JSON格式错误: {e}"}
        except Exception as e:
            logger.error(f"读取JSON文件失败: {e}")
            return {"error": str(e)}
    
    def write_json_file(self, file_path: str, data: Any, indent: int = 2) -> bool:
        """写入JSON文件"""
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=indent, ensure_ascii=False)
            
            logger.info(f"成功写入JSON文件: {file_path}")
            return True
        except Exception as e:
            logger.error(f"写入JSON文件失败: {e}")
            return False
    
    def read_csv_file(self, file_path: str, delimiter: str = ',') -> Dict[str, Any]:
        """读取CSV文件"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            rows = []
            with open(path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f, delimiter=delimiter)
                for row in reader:
                    rows.append(row)
            
            return {
                "success": True,
                "data": rows,
                "row_count": len(rows)
            }
        except Exception as e:
            logger.error(f"读取CSV文件失败: {e}")
            return {"error": str(e)}
    
    def write_csv_file(self, file_path: str, data: List[List[str]], delimiter: str = ',') -> bool:
        """写入CSV文件"""
        try:
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f, delimiter=delimiter)
                writer.writerows(data)
            
            logger.info(f"成功写入CSV文件: {file_path}")
            return True
        except Exception as e:
            logger.error(f"写入CSV文件失败: {e}")
            return False
    
    def copy_file(self, src: str, dst: str) -> bool:
        """复制文件"""
        try:
            src_path = Path(src)
            dst_path = Path(dst)
            
            if not src_path.exists():
                logger.error(f"源文件不存在: {src}")
                return False
            
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            
            logger.info(f"成功复制文件: {src} -> {dst}")
            return True
        except Exception as e:
            logger.error(f"复制文件失败: {e}")
            return False
    
    def move_file(self, src: str, dst: str) -> bool:
        """移动文件"""
        try:
            src_path = Path(src)
            dst_path = Path(dst)
            
            if not src_path.exists():
                logger.error(f"源文件不存在: {src}")
                return False
            
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src_path), str(dst_path))
            
            logger.info(f"成功移动文件: {src} -> {dst}")
            return True
        except Exception as e:
            logger.error(f"移动文件失败: {e}")
            return False
    
    def delete_file(self, file_path: str) -> bool:
        """删除文件"""
        try:
            path = Path(file_path)
            if not path.exists():
                logger.warning(f"文件不存在: {file_path}")
                return False
            
            path.unlink()
            logger.info(f"成功删除文件: {file_path}")
            return True
        except Exception as e:
            logger.error(f"删除文件失败: {e}")
            return False
    
    def create_directory(self, dir_path: str) -> bool:
        """创建目录"""
        try:
            path = Path(dir_path)
            path.mkdir(parents=True, exist_ok=True)
            logger.info(f"成功创建目录: {dir_path}")
            return True
        except Exception as e:
            logger.error(f"创建目录失败: {e}")
            return False
    
    def delete_directory(self, dir_path: str, recursive: bool = False) -> bool:
        """删除目录"""
        try:
            path = Path(dir_path)
            if not path.exists():
                logger.warning(f"目录不存在: {dir_path}")
                return False
            
            if recursive:
                shutil.rmtree(path)
            else:
                path.rmdir()
            
            logger.info(f"成功删除目录: {dir_path}")
            return True
        except Exception as e:
            logger.error(f"删除目录失败: {e}")
            return False
    
    def get_file_hash(self, file_path: str, algorithm: str = 'md5') -> Dict[str, Any]:
        """获取文件哈希值"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            if algorithm not in hashlib.algorithms_available:
                return {"error": f"不支持的哈希算法: {algorithm}"}
            
            hash_obj = hashlib.new(algorithm)
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_obj.update(chunk)
            
            return {
                "success": True,
                "algorithm": algorithm,
                "hash": hash_obj.hexdigest(),
                "file_path": str(path)
            }
        except Exception as e:
            logger.error(f"计算文件哈希失败: {e}")
            return {"error": str(e)}
    
    def compress_file(self, file_path: str, archive_path: str) -> bool:
        """压缩文件"""
        try:
            file_path = Path(file_path)
            archive_path = Path(archive_path)
            
            if not file_path.exists():
                logger.error(f"文件不存在: {file_path}")
                return False
            
            archive_path.parent.mkdir(parents=True, exist_ok=True)
            
            if archive_path.suffix == '.zip':
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    zipf.write(file_path, file_path.name)
            elif archive_path.suffix in ['.tar', '.tar.gz', '.tar.bz2']:
                mode = 'w:gz' if archive_path.suffix == '.tar.gz' else 'w:bz2' if archive_path.suffix == '.tar.bz2' else 'w'
                with tarfile.open(archive_path, mode) as tarf:
                    tarf.add(file_path, arcname=file_path.name)
            else:
                logger.error(f"不支持的压缩格式: {archive_path.suffix}")
                return False
            
            logger.info(f"成功压缩文件: {file_path} -> {archive_path}")
            return True
        except Exception as e:
            logger.error(f"压缩文件失败: {e}")
            return False
    
    def extract_archive(self, archive_path: str, extract_dir: str) -> bool:
        """解压文件"""
        try:
            archive_path = Path(archive_path)
            extract_dir = Path(extract_dir)
            
            if not archive_path.exists():
                logger.error(f"压缩文件不存在: {archive_path}")
                return False
            
            extract_dir.mkdir(parents=True, exist_ok=True)
            
            if archive_path.suffix == '.zip':
                with zipfile.ZipFile(archive_path, 'r') as zipf:
                    zipf.extractall(extract_dir)
            elif archive_path.suffix in ['.tar', '.tar.gz', '.tar.bz2']:
                mode = 'r:gz' if archive_path.suffix == '.tar.gz' else 'r:bz2' if archive_path.suffix == '.tar.bz2' else 'r'
                with tarfile.open(archive_path, mode) as tarf:
                    tarf.extractall(extract_dir)
            else:
                logger.error(f"不支持的压缩格式: {archive_path.suffix}")
                return False
            
            logger.info(f"成功解压文件: {archive_path} -> {extract_dir}")
            return True
        except Exception as e:
            logger.error(f"解压文件失败: {e}")
            return False
    
    def get_file_size(self, file_path: str) -> Dict[str, Any]:
        """获取文件大小"""
        try:
            path = Path(file_path)
            if not path.exists():
                return {"error": "文件不存在"}
            
            size = path.stat().st_size
            return {
                "success": True,
                "size_bytes": size,
                "size_kb": size / 1024,
                "size_mb": size / (1024 * 1024),
                "size_gb": size / (1024 * 1024 * 1024)
            }
        except Exception as e:
            logger.error(f"获取文件大小失败: {e}")
            return {"error": str(e)}
    
    def monitor_file_changes(self, file_path: str, callback) -> bool:
        """监控文件变化"""
        try:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"文件不存在: {file_path}")
                return False
            
            last_modified = path.stat().st_mtime
            
            def check_changes():
                current_modified = path.stat().st_mtime
                if current_modified != last_modified:
                    callback(str(path), current_modified)
                    return True
                return False
            
            return True
        except Exception as e:
            logger.error(f"监控文件变化失败: {e}")
            return False 