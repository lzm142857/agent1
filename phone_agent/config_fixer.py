#!/usr/bin/env python3
"""
配置修复工具
帮助用户快速修复网络连接和配置问题
"""

import json
import os
import sys
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from analysis import AIConfig, AIProvider

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ConfigFixer:
    """配置修复器"""
    
    def __init__(self, config_path: str = "ai_config.json"):
        self.config_path = config_path
        self.config = None
    
    def load_config(self) -> bool:
        """加载配置文件"""
        try:
            if Path(self.config_path).exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                self.config = self._parse_config(config_data)
                logger.info(f"成功加载配置文件: {self.config_path}")
                return True
            else:
                logger.warning(f"配置文件不存在: {self.config_path}")
                return False
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return False
    
    def _parse_config(self, config_data: Dict[str, Any]) -> AIConfig:
        """解析配置文件 - 使用analysis.py中的函数"""
        from analysis import create_ai_config_from_file
        return create_ai_config_from_file(self.config_path)
    
    def check_config(self) -> Dict[str, Any]:
        """检查配置"""
        if not self.config:
            return {"valid": False, "errors": ["配置未加载"]}
        
        validation = self.config.validate_config()
        issues = []
        
        # 检查API密钥
        if not self.config.openai_api_key:
            issues.append("OpenAI API密钥未配置")
        if not self.config.anthropic_api_key:
            issues.append("Anthropic API密钥未配置")
        if not self.config.google_api_key:
            issues.append("Google API密钥未配置")
        if not self.config.doubao_api_key:
            issues.append("豆包API密钥未配置")
        
        # 检查网络配置
        if self.config.timeout <= 0:
            issues.append("超时时间配置错误")
        if self.config.max_retries < 0:
            issues.append("重试次数配置错误")
        
        # 检查代理配置
        if self.config.proxy_url and not self.config.proxy_auth:
            issues.append("代理URL已配置但缺少认证信息")
        
        validation["issues"] = issues
        return validation
    
    def fix_common_issues(self) -> List[str]:
        """修复常见问题"""
        fixes = []
        
        if not self.config:
            return ["配置未加载，无法修复"]
        
        # 修复超时设置
        if self.config.timeout <= 0:
            self.config.timeout = 30
            fixes.append("修复超时时间设置为30秒")
        
        # 修复重试次数
        if self.config.max_retries < 0:
            self.config.max_retries = 3
            fixes.append("修复重试次数设置为3次")
        
        # 修复重试延迟
        if self.config.retry_delay <= 0:
            self.config.retry_delay = 1.0
            fixes.append("修复重试延迟设置为1秒")
        
        # 检查是否有可用的提供商
        available_providers = self.config.get_available_providers()
        if not available_providers:
            fixes.append("警告：没有配置任何AI服务提供商")
        
        return fixes
    
    def create_backup_config(self) -> str:
        """创建备份配置"""
        if not self.config:
            return "配置未加载，无法创建备份"
        
        backup_path = f"{self.config_path}.backup"
        try:
            config_data = {
                "openai": {
                    "api_key": self.config.openai_api_key or "",
                    "base_url": self.config.openai_base_url,
                    "model": self.config.openai_model
                },
                "anthropic": {
                    "api_key": self.config.anthropic_api_key or "",
                    "base_url": self.config.anthropic_base_url,
                    "model": self.config.anthropic_model
                },
                "google": {
                    "api_key": self.config.google_api_key or "",
                    "base_url": self.config.google_base_url,
                    "model": self.config.google_model
                },
                "doubao": {
                    "api_key": self.config.doubao_api_key or "",
                    "base_url": self.config.doubao_base_url,
                    "fast_model": self.config.doubao_fast_model,
                    "deep_model": self.config.doubao_deep_model
                },
                "general": {
                    "default_provider": self.config.default_provider.value,
                    "timeout": self.config.timeout,
                    "max_retries": self.config.max_retries,
                    "retry_delay": self.config.retry_delay
                },
                "proxy": {
                    "url": self.config.proxy_url or "",
                    "auth": self.config.proxy_auth or {}
                }
            }
            
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, ensure_ascii=False, indent=4)
            
            return f"备份配置已保存到: {backup_path}"
        except Exception as e:
            return f"创建备份失败: {e}"
    
    def save_config(self) -> str:
        """保存配置"""
        if not self.config:
            return "配置未加载，无法保存"
        
        try:
            config_data = {
                "openai": {
                    "api_key": self.config.openai_api_key or "",
                    "base_url": self.config.openai_base_url,
                    "model": self.config.openai_model
                },
                "anthropic": {
                    "api_key": self.config.anthropic_api_key or "",
                    "base_url": self.config.anthropic_base_url,
                    "model": self.config.anthropic_model
                },
                "google": {
                    "api_key": self.config.google_api_key or "",
                    "base_url": self.config.google_base_url,
                    "model": self.config.google_model
                },
                "doubao": {
                    "api_key": self.config.doubao_api_key or "",
                    "base_url": self.config.doubao_base_url,
                    "fast_model": self.config.doubao_fast_model,
                    "deep_model": self.config.doubao_deep_model
                },
                "general": {
                    "default_provider": self.config.default_provider.value,
                    "timeout": self.config.timeout,
                    "max_retries": self.config.max_retries,
                    "retry_delay": self.config.retry_delay
                },
                "proxy": {
                    "url": self.config.proxy_url or "",
                    "auth": self.config.proxy_auth or {}
                }
            }
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, ensure_ascii=False, indent=4)
            
            return f"配置已保存到: {self.config_path}"
        except Exception as e:
            return f"保存配置失败: {e}"
    
    def generate_sample_config(self) -> str:
        """生成示例配置"""
        sample_config = {
            "openai": {
                "api_key": "your-openai-api-key-here",
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-4"
            },
            "anthropic": {
                "api_key": "your-anthropic-api-key-here",
                "base_url": "https://api.anthropic.com",
                "model": "claude-3-sonnet-20240229"
            },
            "google": {
                "api_key": "your-google-api-key-here",
                "base_url": "https://generativelanguage.googleapis.com",
                "model": "gemini-pro"
            },
            "doubao": {
                "api_key": "your-doubao-api-key-here",
                "base_url": "https://api.doubao.com",
                "fast_model": "doubao-fast-thinking",
                "deep_model": "doubao-slow-thinking"
            },
            "general": {
                "default_provider": "openai",
                "timeout": 30,
                "max_retries": 3,
                "retry_delay": 1.0
            },
            "proxy": {
                "url": "http://your-proxy-server:port",
                "auth": {
                    "username": "proxy-username",
                    "password": "proxy-password"
                }
            }
        }
        
        sample_path = "ai_config_sample.json"
        try:
            with open(sample_path, 'w', encoding='utf-8') as f:
                json.dump(sample_config, f, ensure_ascii=False, indent=4)
            return f"示例配置已生成: {sample_path}"
        except Exception as e:
            return f"生成示例配置失败: {e}"
    
    def print_diagnostic_report(self):
        """打印诊断报告"""
        print("=" * 60)
        print("配置诊断报告")
        print("=" * 60)
        
        # 检查配置
        if not self.load_config():
            print("❌ 配置文件加载失败")
            print("\n建议:")
            print("1. 检查配置文件是否存在")
            print("2. 检查配置文件格式是否正确")
            print("3. 运行 'python config_fixer.py --generate-sample' 生成示例配置")
            return
        
        # 验证配置
        validation = self.check_config()
        print(f"配置验证: {'✅ 通过' if validation['valid'] else '❌ 失败'}")
        
        # 显示可用提供商
        available_providers = validation.get('available_providers', [])
        if available_providers:
            print(f"可用AI提供商: {', '.join([p.value for p in available_providers])}")
        else:
            print("❌ 没有可用的AI提供商")
        
        # 显示问题
        issues = validation.get('issues', [])
        if issues:
            print("\n发现的问题:")
            for issue in issues:
                print(f"  - {issue}")
        
        # 显示警告
        warnings = validation.get('warnings', [])
        if warnings:
            print("\n警告:")
            for warning in warnings:
                print(f"  - {warning}")
        
        # 显示错误
        errors = validation.get('errors', [])
        if errors:
            print("\n错误:")
            for error in errors:
                print(f"  - {error}")
        
        # 修复建议
        print("\n修复建议:")
        if not available_providers:
            print("1. 配置至少一个AI服务提供商的API密钥")
            print("2. 检查网络连接是否正常")
            print("3. 如果在中国大陆，考虑配置代理")
        
        if self.config.proxy_url:
            print("4. 检查代理配置是否正确")
        
        if self.config.timeout <= 0 or self.config.max_retries < 0:
            print("5. 运行 'python config_fixer.py --fix' 自动修复配置")
        
        print("=" * 60)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="配置修复工具")
    parser.add_argument("--config", "-c", default="ai_config.json", help="配置文件路径")
    parser.add_argument("--check", action="store_true", help="检查配置")
    parser.add_argument("--fix", action="store_true", help="自动修复配置")
    parser.add_argument("--backup", action="store_true", help="创建配置备份")
    parser.add_argument("--generate-sample", action="store_true", help="生成示例配置")
    parser.add_argument("--diagnostic", action="store_true", help="生成诊断报告")
    
    args = parser.parse_args()
    
    # 创建修复器
    fixer = ConfigFixer(args.config)
    
    if args.generate_sample:
        result = fixer.generate_sample_config()
        print(result)
        return
    
    if args.diagnostic:
        fixer.print_diagnostic_report()
        return
    
    if args.check:
        if fixer.load_config():
            validation = fixer.check_config()
            print(f"配置验证结果: {validation}")
        else:
            print("配置加载失败")
        return
    
    if args.fix:
        if fixer.load_config():
            fixes = fixer.fix_common_issues()
            if fixes:
                print("修复的问题:")
                for fix in fixes:
                    print(f"  - {fix}")
                result = fixer.save_config()
                print(result)
            else:
                print("没有发现需要修复的问题")
        else:
            print("配置加载失败，无法修复")
        return
    
    if args.backup:
        if fixer.load_config():
            result = fixer.create_backup_config()
            print(result)
        else:
            print("配置加载失败，无法创建备份")
        return
    
    # 默认显示诊断报告
    fixer.print_diagnostic_report()


if __name__ == "__main__":
    main() 