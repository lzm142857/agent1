"""
网络操作模块
提供各种网络操作功能
"""

import socket
import requests
import urllib.parse
import json
import logging
from typing import Dict, Any, List, Optional, Union
import asyncio
import aiohttp
import time
import ping3

logger = logging.getLogger(__name__)


class NetworkOperations:
    """网络操作类"""
    
    def __init__(self):
        self.session = requests.Session()
        self.timeout = 30
        
    def ping_host(self, host: str, count: int = 4) -> Dict[str, Any]:
        """Ping主机"""
        try:
            results = []
            success_count = 0
            
            for i in range(count):
                try:
                    result = ping3.ping(host, timeout=5)
                    if result is not None:
                        results.append(result * 1000)  # 转换为毫秒
                        success_count += 1
                    else:
                        results.append(None)
                except Exception as e:
                    results.append(None)
                    logger.warning(f"Ping {host} 第{i+1}次失败: {e}")
            
            if success_count == 0:
                return {
                    "success": False,
                    "host": host,
                    "error": "所有ping都失败"
                }
            
            valid_results = [r for r in results if r is not None]
            avg_time = sum(valid_results) / len(valid_results)
            min_time = min(valid_results)
            max_time = max(valid_results)
            
            return {
                "success": True,
                "host": host,
                "sent": count,
                "received": success_count,
                "lost": count - success_count,
                "loss_rate": (count - success_count) / count * 100,
                "min_time": min_time,
                "max_time": max_time,
                "avg_time": avg_time,
                "results": results
            }
        except Exception as e:
            logger.error(f"Ping主机失败: {e}")
            return {
                "success": False,
                "host": host,
                "error": str(e)
            }
    
    def resolve_dns(self, domain: str, record_type: str = 'A') -> Dict[str, Any]:
        """解析DNS记录"""
        try:
            records = []
            
            if record_type.upper() == 'A':
                # 解析A记录（IPv4地址）
                try:
                    ip_address = socket.gethostbyname(domain)
                    records.append(ip_address)
                except socket.gaierror as e:
                    if e.errno == socket.EAI_NONAME:
                        return {
                            "success": False,
                            "domain": domain,
                            "record_type": record_type,
                            "error": "域名不存在"
                        }
                    else:
                        return {
                            "success": False,
                            "domain": domain,
                            "record_type": record_type,
                            "error": f"DNS解析失败: {e}"
                        }
            
            elif record_type.upper() == 'AAAA':
                # 解析AAAA记录（IPv6地址）
                try:
                    # 使用socket.getaddrinfo获取IPv6地址
                    addrinfo = socket.getaddrinfo(domain, None, socket.AF_INET6)
                    for info in addrinfo:
                        ipv6 = info[4][0]
                        if ipv6 not in records:
                            records.append(ipv6)
                except socket.gaierror as e:
                    return {
                        "success": False,
                        "domain": domain,
                        "record_type": record_type,
                        "error": f"IPv6解析失败: {e}"
                    }
            
            elif record_type.upper() == 'MX':
                # 解析MX记录（邮件服务器）
                try:
                    # 使用socket.getaddrinfo获取邮件服务器信息
                    addrinfo = socket.getaddrinfo(domain, 25)  # SMTP端口
                    for info in addrinfo:
                        hostname = info[4][0]
                        if hostname not in records:
                            records.append(hostname)
                except socket.gaierror as e:
                    return {
                        "success": False,
                        "domain": domain,
                        "record_type": record_type,
                        "error": f"MX记录解析失败: {e}"
                    }
            
            elif record_type.upper() == 'CNAME':
                # 解析CNAME记录
                try:
                    # 尝试获取规范名称
                    canonical_name = socket.gethostbyaddr(socket.gethostbyname(domain))[0]
                    records.append(canonical_name)
                except socket.gaierror as e:
                    return {
                        "success": False,
                        "domain": domain,
                        "record_type": record_type,
                        "error": f"CNAME记录解析失败: {e}"
                    }
            
            else:
                return {
                    "success": False,
                    "domain": domain,
                    "record_type": record_type,
                    "error": f"不支持的记录类型: {record_type}"
                }
            
            if not records:
                return {
                    "success": False,
                    "domain": domain,
                    "record_type": record_type,
                    "error": "没有找到记录"
                }
            
            return {
                "success": True,
                "domain": domain,
                "record_type": record_type,
                "records": records,
                "count": len(records)
            }
            
        except Exception as e:
            logger.error(f"DNS解析失败: {e}")
            return {
                "success": False,
                "domain": domain,
                "record_type": record_type,
                "error": str(e)
            }
    
    def check_port(self, host: str, port: int) -> Dict[str, Any]:
        """检查端口是否开放"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((host, port))
            sock.close()
            
            is_open = result == 0
            
            return {
                "success": True,
                "host": host,
                "port": port,
                "is_open": is_open,
                "status": "open" if is_open else "closed"
            }
        except Exception as e:
            logger.error(f"检查端口失败: {e}")
            return {
                "success": False,
                "host": host,
                "port": port,
                "error": str(e)
            }
    
    def scan_ports(self, host: str, start_port: int = 1, end_port: int = 1024) -> Dict[str, Any]:
        """扫描端口范围"""
        try:
            open_ports = []
            closed_ports = []
            
            for port in range(start_port, end_port + 1):
                result = self.check_port(host, port)
                if result["success"] and result["is_open"]:
                    open_ports.append(port)
                else:
                    closed_ports.append(port)
            
            return {
                "success": True,
                "host": host,
                "start_port": start_port,
                "end_port": end_port,
                "open_ports": open_ports,
                "closed_ports": closed_ports,
                "open_count": len(open_ports),
                "closed_count": len(closed_ports),
                "total_scanned": end_port - start_port + 1
            }
        except Exception as e:
            logger.error(f"端口扫描失败: {e}")
            return {
                "success": False,
                "host": host,
                "error": str(e)
            }
    
    def get_http_request(self, url: str, headers: Dict[str, str] = None, timeout: int = None) -> Dict[str, Any]:
        """发送HTTP GET请求"""
        try:
            if timeout is None:
                timeout = self.timeout
            
            response = self.session.get(url, headers=headers, timeout=timeout)
            
            return {
                "success": True,
                "url": url,
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "content": response.text,
                "content_length": len(response.content),
                "encoding": response.encoding,
                "elapsed_time": response.elapsed.total_seconds()
            }
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "url": url,
                "error": "请求超时"
            }
        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "url": url,
                "error": "连接错误"
            }
        except Exception as e:
            logger.error(f"HTTP GET请求失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    def post_http_request(self, url: str, data: Any = None, json_data: Any = None, 
                         headers: Dict[str, str] = None, timeout: int = None) -> Dict[str, Any]:
        """发送HTTP POST请求"""
        try:
            if timeout is None:
                timeout = self.timeout
            
            response = self.session.post(url, data=data, json=json_data, headers=headers, timeout=timeout)
            
            return {
                "success": True,
                "url": url,
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "content": response.text,
                "content_length": len(response.content),
                "encoding": response.encoding,
                "elapsed_time": response.elapsed.total_seconds()
            }
        except requests.exceptions.Timeout:
            return {
                "success": False,
                "url": url,
                "error": "请求超时"
            }
        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "url": url,
                "error": "连接错误"
            }
        except Exception as e:
            logger.error(f"HTTP POST请求失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    def download_file(self, url: str, local_path: str, chunk_size: int = 8192) -> Dict[str, Any]:
        """下载文件"""
        try:
            response = self.session.get(url, stream=True, timeout=self.timeout)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded_size = 0
            
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
            
            return {
                "success": True,
                "url": url,
                "local_path": local_path,
                "total_size": total_size,
                "downloaded_size": downloaded_size,
                "status_code": response.status_code
            }
        except Exception as e:
            logger.error(f"下载文件失败: {e}")
            return {
                "success": False,
                "url": url,
                "local_path": local_path,
                "error": str(e)
            }
    
    def get_local_ip(self) -> Dict[str, Any]:
        """获取本机IP地址"""
        try:
            # 获取本机主机名
            hostname = socket.gethostname()
            
            # 获取本机IP地址
            local_ip = socket.gethostbyname(hostname)
            
            # 获取外网IP（通过访问外部服务）
            try:
                response = requests.get('https://api.ipify.org', timeout=5)
                public_ip = response.text
            except:
                public_ip = "无法获取"
            
            return {
                "success": True,
                "hostname": hostname,
                "local_ip": local_ip,
                "public_ip": public_ip
            }
        except Exception as e:
            logger.error(f"获取本机IP失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def check_connectivity(self, hosts: List[str] = None) -> Dict[str, Any]:
        """检查网络连通性"""
        if hosts is None:
            hosts = ['8.8.8.8', '1.1.1.1', 'google.com']
        
        results = {}
        for host in hosts:
            results[host] = self.ping_host(host, count=1)
        
        return {
            "success": True,
            "hosts": results,
            "summary": {
                "total": len(hosts),
                "reachable": sum(1 for r in results.values() if r["success"]),
                "unreachable": sum(1 for r in results.values() if not r["success"])
            }
        }
    
    def get_network_info(self) -> Dict[str, Any]:
        """获取网络信息"""
        try:
            import psutil
            
            network_info = {}
            
            # 获取网络接口信息
            net_io = psutil.net_io_counters()
            network_info["interfaces"] = {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            }
            
            # 获取网络连接信息
            connections = psutil.net_connections()
            network_info["connections"] = {
                "total": len(connections),
                "established": len([c for c in connections if c.status == 'ESTABLISHED']),
                "listening": len([c for c in connections if c.status == 'LISTEN'])
            }
            
            # 获取本机IP信息
            ip_info = self.get_local_ip()
            if ip_info["success"]:
                network_info["ip_info"] = ip_info
            
            return {
                "success": True,
                "network_info": network_info
            }
        except Exception as e:
            logger.error(f"获取网络信息失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def test_bandwidth(self, url: str = "https://httpbin.org/stream/100") -> Dict[str, Any]:
        """测试网络带宽"""
        try:
            start_time = time.time()
            response = self.session.get(url, stream=True, timeout=self.timeout)
            response.raise_for_status()
            
            total_size = 0
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    total_size += len(chunk)
            
            end_time = time.time()
            duration = end_time - start_time
            
            # 计算带宽（MB/s）
            bandwidth = (total_size / 1024 / 1024) / duration
            
            return {
                "success": True,
                "url": url,
                "total_size_bytes": total_size,
                "total_size_mb": total_size / 1024 / 1024,
                "duration_seconds": duration,
                "bandwidth_mbps": bandwidth,
                "bandwidth_mb_per_sec": bandwidth
            }
        except Exception as e:
            logger.error(f"带宽测试失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    def validate_url(self, url: str) -> Dict[str, Any]:
        """验证URL格式"""
        try:
            parsed = urllib.parse.urlparse(url)
            
            is_valid = all([
                parsed.scheme in ['http', 'https', 'ftp', 'file'],
                parsed.netloc or parsed.path
            ])
            
            return {
                "success": True,
                "url": url,
                "is_valid": is_valid,
                "scheme": parsed.scheme,
                "netloc": parsed.netloc,
                "path": parsed.path,
                "query": parsed.query,
                "fragment": parsed.fragment
            }
        except Exception as e:
            logger.error(f"URL验证失败: {e}")
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    def get_ssl_info(self, host: str, port: int = 443) -> Dict[str, Any]:
        """获取SSL证书信息"""
        try:
            import ssl
            import socket
            
            context = ssl.create_default_context()
            with socket.create_connection((host, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert()
                    
                    return {
                        "success": True,
                        "host": host,
                        "port": port,
                        "subject": dict(x[0] for x in cert['subject']),
                        "issuer": dict(x[0] for x in cert['issuer']),
                        "version": cert['version'],
                        "serial_number": cert['serialNumber'],
                        "not_before": cert['notBefore'],
                        "not_after": cert['notAfter'],
                        "san": cert.get('subjectAltName', [])
                    }
        except Exception as e:
            logger.error(f"获取SSL信息失败: {e}")
            return {
                "success": False,
                "host": host,
                "port": port,
                "error": str(e)
            } 