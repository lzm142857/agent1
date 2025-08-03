#!/usr/bin/env python3
"""
语音Agent运行器
专门用于运行语音agent，处理语音输入并输出需求分析
"""

import asyncio
import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import List, Optional, Dict, Any

# 导入语音agent相关模块
from voice_agent import VoiceAgent, create_voice_agent, process_voice_file, VoiceInput
from analysis import create_ai_config_from_env, AIConfig, AIProvider

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('voice_agent.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class VoiceAgentRunner:
    """语音Agent运行器"""
    
    def __init__(self, config_path: str = None, output_file: str = "voice_agent_output.txt"):
        self.config_path = config_path
        self.output_file = output_file
        self.agent: Optional[VoiceAgent] = None
        self.ai_config: Optional[AIConfig] = None
        
    async def initialize(self):
        """初始化语音Agent"""
        logger.info("正在初始化语音Agent...")
        
        try:
            # 加载AI配置
            if self.config_path and Path(self.config_path).exists():
                logger.info(f"从文件加载配置: {self.config_path}")
                self.ai_config = self._load_config_from_file(self.config_path)
            else:
                logger.info("从环境变量加载配置")
                self.ai_config = create_ai_config_from_env()
            
            # 验证配置
            validation = self.ai_config.validate_config()
            if not validation["valid"]:
                logger.error(f"配置验证失败: {validation['errors']}")
                return False
            
            logger.info(f"可用的AI提供商: {[p.value for p in validation['available_providers']]}")
            
            # 创建语音Agent实例
            self.agent = await create_voice_agent(
                ai_config=self.ai_config,
                output_file=self.output_file
            )
            
            logger.info("语音Agent初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            return False
    
    def _load_config_from_file(self, config_path: str) -> AIConfig:
        """从文件加载配置"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            # 创建AIConfig实例
            ai_config = AIConfig()
            
            # 设置主要提供商
            if 'primary_provider' in config_data:
                ai_config.primary_provider = AIProvider(config_data['primary_provider'])
            
            # 设置API密钥
            if 'api_keys' in config_data:
                ai_config.api_keys = config_data['api_keys']
            
            # 设置其他配置
            if 'timeout' in config_data:
                ai_config.timeout = config_data['timeout']
            if 'max_retries' in config_data:
                ai_config.max_retries = config_data['max_retries']
            if 'temperature' in config_data:
                ai_config.temperature = config_data['temperature']
            if 'max_tokens' in config_data:
                ai_config.max_tokens = config_data['max_tokens']
            
            return ai_config
            
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return create_ai_config_from_env()
    
    async def process_text(self, text: str, session_id: str = None) -> Optional[Dict[str, Any]]:
        """处理文本输入（用于测试）"""
        if not self.agent:
            logger.error("Agent未初始化")
            return None
        
        try:
            logger.info(f"处理文本输入: {text}")
            
            # 使用语音agent处理文本
            output = await self.agent.process_text_input(text, session_id)
            
            # 转换为字典格式
            result = {
                'session_id': output.session_id,
                'requirements': [],
                'summary': output.summary,
                'recommendations': output.recommendations,
                'next_actions': output.next_actions,
                'timestamp': output.timestamp
            }
            
            # 转换需求对象
            for req in output.requirements:
                result['requirements'].append({
                    'requirement_type': req.requirement_type,
                    'content': req.content,
                    'priority': req.priority,
                    'confidence': req.confidence,
                    'emotion': req.emotion,
                    'urgency': req.urgency,
                    'category': req.category,
                    'keywords': req.keywords,
                    'original_text': req.original_text
                })
            
            logger.info(f"处理完成，识别需求类型: {result['requirements'][0]['requirement_type'] if result['requirements'] else '无'}")
            return result
            
        except Exception as e:
            logger.error(f"处理文本失败: {e}")
            return None
    
    async def process_voice_file(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """处理语音文件"""
        if not self.agent:
            logger.error("Agent未初始化")
            return None
        
        try:
            logger.info(f"处理语音文件: {audio_file_path}")
            
            # 使用语音agent处理语音文件
            output = await process_voice_file(audio_file_path, self.ai_config)
            
            # 转换为字典格式
            result = {
                'session_id': output.session_id,
                'requirements': [],
                'summary': output.summary,
                'recommendations': output.recommendations,
                'next_actions': output.next_actions,
                'timestamp': output.timestamp
            }
            
            # 转换需求对象
            for req in output.requirements:
                result['requirements'].append({
                    'requirement_type': req.requirement_type,
                    'content': req.content,
                    'priority': req.priority,
                    'confidence': req.confidence,
                    'emotion': req.emotion,
                    'urgency': req.urgency,
                    'category': req.category,
                    'keywords': req.keywords,
                    'original_text': req.original_text
                })
            
            logger.info(f"处理完成，识别需求类型: {result['requirements'][0]['requirement_type'] if result['requirements'] else '无'}")
            return result
            
        except Exception as e:
            logger.error(f"处理语音文件失败: {e}")
            return None
    
    def get_status(self) -> Dict[str, Any]:
        """获取运行状态"""
        return {
            'agent_initialized': self.agent is not None,
            'ai_config_loaded': self.ai_config is not None,
            'output_file': self.output_file,
            'timestamp': time.time()
        }
    
    async def shutdown(self):
        """关闭Agent"""
        logger.info("正在关闭语音Agent...")
        if self.agent:
            # 清理资源
            pass
        logger.info("语音Agent已关闭")


async def interactive_mode(runner: VoiceAgentRunner):
    """交互模式"""
    print("=== 语音Agent交互模式 ===")
    print("输入文本进行需求分析，输入 'quit' 退出")
    print("=" * 50)
    
    while True:
        try:
            text = input("\n请输入文本: ").strip()
            
            if text.lower() in ['quit', 'exit', '退出']:
                print("退出交互模式")
                break
            
            if not text:
                print("请输入有效的文本")
                continue
            
            # 处理文本
            result = await runner.process_text(text)
            
            if result:
                print("\n=== 需求分析结果 ===")
                print(f"会话ID: {result['session_id']}")
                print(f"总结: {result['summary']}")
                
                if result['requirements']:
                    req = result['requirements'][0]
                    print(f"\n需求详情:")
                    print(f"  类型: {req['requirement_type']}")
                    print(f"  内容: {req['content']}")
                    print(f"  优先级: {req['priority']}")
                    print(f"  置信度: {req['confidence']:.2f}")
                    print(f"  情感: {req['emotion']}")
                    print(f"  紧急程度: {req['urgency']}")
                    print(f"  类别: {req['category']}")
                    if req['keywords']:
                        print(f"  关键词: {', '.join(req['keywords'])}")
                
                print(f"\n建议:")
                for i, rec in enumerate(result['recommendations'], 1):
                    print(f"  {i}. {rec}")
                
                print(f"\n下一步行动:")
                for i, action in enumerate(result['next_actions'], 1):
                    print(f"  {i}. {action}")
                
                print("=" * 50)
            else:
                print("处理失败，请重试")
                
        except KeyboardInterrupt:
            print("\n\n用户中断，退出交互模式")
            break
        except Exception as e:
            print(f"发生错误: {e}")


async def batch_mode(runner: VoiceAgentRunner, input_file: str):
    """批处理模式"""
    print(f"=== 批处理模式 ===")
    print(f"处理文件: {input_file}")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        print(f"共读取 {len(lines)} 行文本")
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line:
                continue
            
            print(f"\n处理第 {i} 行: {line[:50]}...")
            
            result = await runner.process_text(line, f"batch_session_{i}")
            
            if result and result['requirements']:
                req = result['requirements'][0]
                print(f"  识别需求: {req['requirement_type']} (优先级: {req['priority']})")
            else:
                print("  处理失败")
        
        print("\n批处理完成")
        
    except Exception as e:
        print(f"批处理失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='语音Agent运行器')
    parser.add_argument('--config', '-c', help='配置文件路径')
    parser.add_argument('--output', '-o', default='voice_agent_output.txt', help='输出文件路径')
    parser.add_argument('--mode', '-m', choices=['interactive', 'batch'], default='interactive', help='运行模式')
    parser.add_argument('--input-file', '-i', help='批处理模式下的输入文件')
    parser.add_argument('--text', '-t', help='直接处理文本')
    
    args = parser.parse_args()
    
    async def run():
        # 初始化
        runner = VoiceAgentRunner(args.config, args.output)
        
        if not await runner.initialize():
            print("初始化失败，程序退出")
            return
        
        try:
            if args.text:
                # 直接处理文本
                result = await runner.process_text(args.text)
                if result:
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    print("处理失败")
            elif args.mode == 'interactive':
                # 交互模式
                await interactive_mode(runner)
            elif args.mode == 'batch':
                # 批处理模式
                if not args.input_file:
                    print("批处理模式需要指定输入文件 (--input-file)")
                    return
                await batch_mode(runner, args.input_file)
        finally:
            await runner.shutdown()
    
    # 运行
    asyncio.run(run())


if __name__ == "__main__":
    main() 