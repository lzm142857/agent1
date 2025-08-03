#!/usr/bin/env python3
"""
Phone Agent 主程序
整合语音识别、需求分析和AI处理功能
"""

import asyncio
import argparse
import json
import logging
import sys
import time
import os
from pathlib import Path
from typing import List, Optional, Dict, Any

# 导入相关模块
from voice_agent import VoiceAgent, create_voice_agent, process_voice_file
from agent_main import AgentMain, create_agent_main, process_analysis_results
from analysis import create_ai_config_from_env, AIConfig, AIProvider
from input_information import VoiceInput, VoiceRecognitionResult, VoiceRecognitionClient, VoiceRecognitionProvider, AudioConfig, AudioFormat, VoiceInputType
from stream_ai_analyzer import AnalysisResult, AnalysisType
from thinking_modes import ThinkingConfig, ThinkingMode
from models import UserRequirement, AgentOutput, VoiceOutput

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('phone_agent.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class PhoneAgentSystem:
    """Phone Agent 系统主控制器"""
    
    def __init__(self, config_path: str = None, output_dir: str = "outputs"):
        self.config_path = config_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 初始化组件
        self.ai_config: Optional[AIConfig] = None
        self.voice_agent: Optional[VoiceAgent] = None
        self.agent_main: Optional[AgentMain] = None
        self.voice_recognition_client: Optional[VoiceRecognitionClient] = None
        
        # 状态管理
        self.is_initialized = False
        self.current_session_id = None
        
    async def initialize(self) -> bool:
        """初始化整个系统"""
        logger.info("正在初始化 Phone Agent 系统...")
        
        try:
            # 1. 加载AI配置
            if self.config_path and Path(self.config_path).exists():
                logger.info(f"从文件加载配置: {self.config_path}")
                self.ai_config = self._load_config_from_file(self.config_path)
            else:
                logger.info("从环境变量加载配置")
                self.ai_config = create_ai_config_from_env()
            
            # 验证AI配置
            validation = self.ai_config.validate_config()
            if not validation["valid"]:
                logger.error(f"AI配置验证失败: {validation['errors']}")
                return False
            
            logger.info(f"可用的AI提供商: {[p.value for p in validation['available_providers']]}")
            
            # 2. 初始化语音识别客户端
            self.voice_recognition_client = VoiceRecognitionClient(
                provider=VoiceRecognitionProvider.LOCAL
            )
            
            # 3. 初始化语音Agent
            self.voice_agent = await create_voice_agent(
                ai_config=self.ai_config,
                output_file=str(self.output_dir / "voice_agent_output.txt")
            )
            
            # 4. 初始化主Agent
            thinking_config = ThinkingConfig(
                enable_caching=True,
                cache_ttl=300.0,
                fast_threshold=0.5,
                deep_timeout=30.0,
                max_concurrent_deep=3
            )
            
            self.agent_main = await create_agent_main(
                enable_queue=True,
                max_queue_size=1000,
                thinking_config=thinking_config,
                ai_config=self.ai_config
            )
            
            # 5. 启动队列处理
            await self.agent_main.start_queue_processing()
            
            self.is_initialized = True
            logger.info("Phone Agent 系统初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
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
                ai_config.default_provider = AIProvider(config_data['primary_provider'])
            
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
    
    async def process_text_input(self, text: str, user_id: str = "default_user") -> Dict[str, Any]:
        """处理文本输入"""
        if not self.is_initialized:
            logger.error("系统未初始化")
            return None
        
        # 生成会话ID
        session_id = f"text_session_{int(time.time())}"
        self.current_session_id = session_id
        
        try:
            logger.info(f"处理文本输入: {text}")
            
            # 1. 使用语音Agent处理文本
            voice_output = await self.voice_agent.process_text_input(text, session_id)
            
            # 2. 将语音Agent的输出转换为分析结果
            analysis_results = self._convert_voice_output_to_analysis_results(voice_output)
            
            # 3. 使用主Agent进行深度分析
            agent_output = await self.agent_main.process_session(
                user_id, session_id, analysis_results
            )
            
            # 4. 合并结果
            result = self._merge_outputs(voice_output, agent_output)
            
            logger.info(f"文本处理完成，识别需求类型: {result['primary_requirement_type']}")
            return result
            
        except Exception as e:
            logger.error(f"处理文本失败: {e}")
            
            # 即使处理失败，也保存基本信息
            error_result = {
                'session_id': session_id,
                'user_id': user_id,
                'primary_requirement_type': '处理失败',
                'requirements': [],
                'summary': f'处理失败: {str(e)}',
                'recommendations': ['请检查网络连接', '稍后重试'],
                'next_actions': ['重新尝试'],
                'actions_taken': [],
                'thinking_results': [],
                'text_output': f'处理失败: {str(e)}',
                'voice_output': f'处理失败: {str(e)}',
                'timestamp': time.time(),
                'processing_stats': {
                    'voice_agent_requirements_count': 0,
                    'agent_main_requirements_count': 0,
                    'thinking_results_count': 0,
                    'recommendations_count': 2
                }
            }
            
            # 保存错误信息到思考文件
            self._save_thinking_content(error_result)
            
            return None
    
    async def process_voice_file(self, audio_file_path: str, user_id: str = "default_user") -> Dict[str, Any]:
        """处理语音文件"""
        if not self.is_initialized:
            logger.error("系统未初始化")
            return None
        
        try:
            logger.info(f"处理语音文件: {audio_file_path}")
            
            # 生成会话ID
            session_id = f"voice_session_{int(time.time())}"
            self.current_session_id = session_id
            
            # 1. 使用语音Agent处理语音文件
            voice_output = await process_voice_file(audio_file_path, self.ai_config)
            voice_output.session_id = session_id
            
            # 2. 将语音Agent的输出转换为分析结果
            analysis_results = self._convert_voice_output_to_analysis_results(voice_output)
            
            # 3. 使用主Agent进行深度分析
            agent_output = await self.agent_main.process_session(
                user_id, session_id, analysis_results
            )
            
            # 4. 合并结果
            result = self._merge_outputs(voice_output, agent_output)
            
            logger.info(f"语音处理完成，识别需求类型: {result['primary_requirement_type']}")
            return result
            
        except Exception as e:
            logger.error(f"处理语音文件失败: {e}")
            return None
    
    async def process_voice_input(self, voice_input: VoiceInput, user_id: str = "default_user") -> Dict[str, Any]:
        """处理语音输入"""
        if not self.is_initialized:
            logger.error("系统未初始化")
            return None
        
        try:
            logger.info(f"处理语音输入: {voice_input.input_type.value}")
            
            # 生成会话ID
            session_id = f"voice_input_session_{int(time.time())}"
            self.current_session_id = session_id
            voice_input.session_id = session_id
            
            # 1. 语音识别
            recognition_results = []
            async for result in self.voice_recognition_client.recognize(
                voice_input.audio_data, voice_input.audio_config
            ):
                recognition_results.append(result)
            
            if not recognition_results:
                logger.warning("语音识别未返回结果")
                return None
            
            # 2. 合并识别结果
            combined_text = " ".join([r.text for r in recognition_results])
            logger.info(f"语音识别结果: {combined_text}")
            
            # 3. 使用语音Agent处理识别文本
            voice_output = await self.voice_agent.process_text_input(combined_text, session_id)
            
            # 4. 将语音Agent的输出转换为分析结果
            analysis_results = self._convert_voice_output_to_analysis_results(voice_output)
            
            # 5. 使用主Agent进行深度分析
            agent_output = await self.agent_main.process_session(
                user_id, session_id, analysis_results
            )
            
            # 6. 合并结果
            result = self._merge_outputs(voice_output, agent_output)
            result['recognition_results'] = [
                {
                    'text': r.text,
                    'confidence': r.confidence,
                    'language': r.language,
                    'duration': r.duration
                } for r in recognition_results
            ]
            
            logger.info(f"语音输入处理完成，识别需求类型: {result['primary_requirement_type']}")
            return result
            
        except Exception as e:
            logger.error(f"处理语音输入失败: {e}")
            return None
    
    def _convert_voice_output_to_analysis_results(self, voice_output: VoiceOutput) -> List[AnalysisResult]:
        """将语音Agent输出转换为分析结果"""
        analysis_results = []
        
        for req in voice_output.requirements:
            # 创建分析结果
            result = AnalysisResult(
                content=req.content,
                analysis_type=AnalysisType.REQUIREMENT_ANALYSIS,
                confidence=req.confidence,
                timestamp=req.timestamp,
                metadata={
                    'requirement_type': req.requirement_type,
                    'priority': req.priority,
                    'emotion': req.emotion,
                    'urgency': req.urgency,
                    'category': req.category,
                    'keywords': req.keywords,
                    'original_text': req.original_text,
                    'ai_response': voice_output.summary
                }
            )
            analysis_results.append(result)
        
        return analysis_results
    
    def _merge_outputs(self, voice_output: VoiceOutput, agent_output: AgentOutput) -> Dict[str, Any]:
        """合并语音Agent和主Agent的输出"""
        # 确定主要需求类型
        primary_requirement_type = "未知"
        if voice_output.requirements:
            primary_requirement = voice_output.requirements[0]
            primary_requirement_type = primary_requirement.requirement_type
        
        # 合并结果
        result = {
            'session_id': agent_output.session_id,
            'user_id': agent_output.user_id,
            'primary_requirement_type': primary_requirement_type,
            'requirements': [],
            'summary': voice_output.summary,
            'recommendations': agent_output.recommendations,
            'next_actions': voice_output.next_actions,
            'actions_taken': agent_output.actions_taken,
            'thinking_results': [],
            'text_output': agent_output.text_output,
            'voice_output': agent_output.voice_output,
            'timestamp': agent_output.timestamp,
            'processing_stats': {
                'voice_agent_requirements_count': len(voice_output.requirements),
                'agent_main_requirements_count': len(agent_output.identified_requirements),
                'thinking_results_count': len(agent_output.thinking_results),
                'recommendations_count': len(agent_output.recommendations)
            }
        }
        
        # 转换需求对象
        for req in voice_output.requirements:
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
        
        # 转换思考结果
        for thinking_result in agent_output.thinking_results:
            result['thinking_results'].append({
                'mode': thinking_result.mode.value,
                'content': thinking_result.content,
                'confidence': thinking_result.confidence,
                'processing_time': thinking_result.processing_time
            })
        
        # 保存思考内容到phone_agent_text.txt
        self._save_thinking_content(result)
        
        return result
    
    def _save_thinking_content(self, result: Dict[str, Any]):
        """保存思考内容到phone_agent_text.txt文件"""
        try:
            thinking_file = self.output_dir / "phone_agent_text.txt"
            
            # 准备思考内容
            thinking_content = []
            thinking_content.append(f"=== 会话 {result['session_id']} - {time.strftime('%Y-%m-%d %H:%M:%S')} ===")
            thinking_content.append(f"用户ID: {result['user_id']}")
            thinking_content.append(f"主要需求类型: {result['primary_requirement_type']}")
            thinking_content.append(f"总结: {result['summary']}")
            thinking_content.append("")
            
            # 添加需求信息
            if result['requirements']:
                thinking_content.append("需求分析:")
                for i, req in enumerate(result['requirements'], 1):
                    thinking_content.append(f"  {i}. 类型: {req['requirement_type']}")
                    thinking_content.append(f"     内容: {req['content']}")
                    thinking_content.append(f"     优先级: {req['priority']}")
                    thinking_content.append(f"     置信度: {req['confidence']:.2f}")
                    if req['emotion']:
                        thinking_content.append(f"     情感: {req['emotion']}")
                    if req['urgency']:
                        thinking_content.append(f"     紧急程度: {req['urgency']}")
                thinking_content.append("")
            
            # 添加思考结果
            if result['thinking_results']:
                thinking_content.append("思考过程:")
                for i, thinking in enumerate(result['thinking_results'], 1):
                    thinking_content.append(f"  {i}. 思考模式: {thinking['mode']}")
                    thinking_content.append(f"     处理时间: {thinking['processing_time']:.3f}秒")
                    thinking_content.append(f"     置信度: {thinking['confidence']:.2f}")
                    thinking_content.append(f"     思考内容: {thinking['content']}")
                    thinking_content.append("")
            
            # 添加建议和行动
            if result['recommendations']:
                thinking_content.append("生成建议:")
                for i, rec in enumerate(result['recommendations'], 1):
                    thinking_content.append(f"  {i}. {rec}")
                thinking_content.append("")
            
            if result['next_actions']:
                thinking_content.append("下一步行动:")
                for i, action in enumerate(result['next_actions'], 1):
                    thinking_content.append(f"  {i}. {action}")
                thinking_content.append("")
            
            # 添加文本和语音输出
            if result['text_output']:
                thinking_content.append("文本输出:")
                thinking_content.append(result['text_output'])
                thinking_content.append("")
            
            if result['voice_output']:
                thinking_content.append("语音输出:")
                thinking_content.append(result['voice_output'])
                thinking_content.append("")
            
            thinking_content.append("=" * 80)
            thinking_content.append("")
            
            # 写入文件（追加模式）
            with open(thinking_file, 'a', encoding='utf-8') as f:
                f.write('\n'.join(thinking_content))
            
            logger.info(f"思考内容已保存到: {thinking_file}")
            
        except Exception as e:
            logger.error(f"保存思考内容失败: {e}")
    
    def get_thinking_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取历史思考内容，供其他agent调用"""
        try:
            thinking_file = self.output_dir / "phone_agent_text.txt"
            if not thinking_file.exists():
                return []
            
            with open(thinking_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析历史思考内容
            sessions = []
            current_session = {}
            lines = content.split('\n')
            
            for line in lines:
                line = line.strip()
                if line.startswith('=== 会话 ') and line.endswith(' ==='):
                    # 保存前一个会话
                    if current_session:
                        sessions.append(current_session)
                    
                    # 开始新会话
                    current_session = {
                        'session_id': line.split('会话 ')[1].split(' - ')[0],
                        'timestamp': line.split(' - ')[1].split(' ===')[0],
                        'content': []
                    }
                elif line and current_session:
                    current_session['content'].append(line)
            
            # 添加最后一个会话
            if current_session:
                sessions.append(current_session)
            
            # 返回最近的limit个会话
            return sessions[-limit:] if limit > 0 else sessions
            
        except Exception as e:
            logger.error(f"读取思考历史失败: {e}")
            return []
    
    def get_thinking_context(self, session_id: str = None) -> str:
        """获取特定会话的思考上下文，供其他agent调用"""
        try:
            thinking_file = self.output_dir / "phone_agent_text.txt"
            if not thinking_file.exists():
                return ""
            
            with open(thinking_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if session_id:
                # 查找特定会话
                sessions = content.split('=== 会话 ')
                for session in sessions[1:]:  # 跳过第一个空部分
                    if session.startswith(f"{session_id} -"):
                        return session
            
            # 如果没有指定session_id，返回最近的内容
            return content[-5000:] if len(content) > 5000 else content
            
        except Exception as e:
            logger.error(f"读取思考上下文失败: {e}")
            return ""
    
    async def interactive_mode(self):
        """交互模式"""
        print("=== Phone Agent 交互模式 ===")
        print("支持的命令:")
        print("  text <内容> - 处理文本输入")
        print("  voice <音频文件路径> - 处理语音文件")
        print("  status - 查看系统状态")
        print("  quit - 退出")
        print("=" * 50)
        
        while True:
            try:
                command = input("\n请输入命令: ").strip()
                
                if command.lower() in ['quit', 'exit', '退出']:
                    print("退出交互模式")
                    break
                
                if command.lower() == 'status':
                    self._print_status()
                    continue
                
                if command.startswith('text '):
                    text = command[5:].strip()
                    if text:
                        result = await self.process_text_input(text)
                        if result:
                            self._print_result(result)
                        else:
                            print("处理失败")
                    else:
                        print("请输入文本内容")
                    continue
                
                if command.startswith('voice '):
                    file_path = command[6:].strip()
                    if file_path and Path(file_path).exists():
                        result = await self.process_voice_file(file_path)
                        if result:
                            self._print_result(result)
                        else:
                            print("处理失败")
                    else:
                        print("文件不存在或路径无效")
                    continue
                
                print("未知命令，请重试")
                
            except KeyboardInterrupt:
                print("\n\n用户中断，退出交互模式")
                break
            except Exception as e:
                print(f"发生错误: {e}")
    
    def _print_status(self):
        """打印系统状态"""
        print("\n=== 系统状态 ===")
        print(f"初始化状态: {'已初始化' if self.is_initialized else '未初始化'}")
        print(f"当前会话ID: {self.current_session_id or '无'}")
        print(f"输出目录: {self.output_dir}")
        
        if self.ai_config:
            validation = self.ai_config.validate_config()
            print(f"AI配置状态: {'有效' if validation['valid'] else '无效'}")
            print(f"可用AI提供商: {[p.value for p in validation['available_providers']]}")
        
        if self.agent_main:
            queue_status = self.agent_main.get_queue_status()
            print(f"队列状态: {queue_status}")
        
        print("=" * 30)
    
    def _print_result(self, result: Dict[str, Any]):
        """打印处理结果"""
        print("\n=== 处理结果 ===")
        print(f"会话ID: {result['session_id']}")
        print(f"主要需求类型: {result['primary_requirement_type']}")
        print(f"总结: {result['summary']}")
        
        if result['requirements']:
            print(f"\n需求详情:")
            for i, req in enumerate(result['requirements'], 1):
                print(f"  {i}. 类型: {req['requirement_type']}")
                print(f"     内容: {req['content']}")
                print(f"     优先级: {req['priority']}")
                print(f"     置信度: {req['confidence']:.2f}")
                if req['emotion']:
                    print(f"     情感: {req['emotion']}")
                if req['urgency']:
                    print(f"     紧急程度: {req['urgency']}")
        
        if result['recommendations']:
            print(f"\n建议:")
            for i, rec in enumerate(result['recommendations'], 1):
                print(f"  {i}. {rec}")
        
        if result['next_actions']:
            print(f"\n下一步行动:")
            for i, action in enumerate(result['next_actions'], 1):
                print(f"  {i}. {action}")
        
        if result['thinking_results']:
            print(f"\n思考结果:")
            for i, thinking in enumerate(result['thinking_results'], 1):
                print(f"  {i}. 模式: {thinking['mode']}")
                print(f"     处理时间: {thinking['processing_time']:.3f}s")
                print(f"     置信度: {thinking['confidence']:.2f}")
                print(f"     内容: {thinking['content'][:100]}...")
        
        print("=" * 50)
    
    async def shutdown(self):
        """关闭系统"""
        logger.info("正在关闭 Phone Agent 系统...")
        
        if self.agent_main:
            await self.agent_main.stop_queue_processing()
        
        logger.info("Phone Agent 系统已关闭")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='Phone Agent 主程序')
    parser.add_argument('--config', '-c', help='配置文件路径')
    parser.add_argument('--output-dir', '-o', default='outputs', help='输出目录')
    parser.add_argument('--mode', '-m', choices=['interactive', 'text', 'voice'], default='interactive', help='运行模式')
    parser.add_argument('--input', '-i', help='输入内容（文本或音频文件路径）')
    parser.add_argument('--text', '-t', help='直接处理文本输入')
    parser.add_argument('--user-id', '-u', default='default_user', help='用户ID')
    
    args = parser.parse_args()
    
    # 创建系统实例
    system = PhoneAgentSystem(args.config, args.output_dir)
    
    # 初始化系统
    if not await system.initialize():
        print("系统初始化失败，程序退出")
        return
    
    try:
        if args.text:
            # 直接处理文本
            result = await system.process_text_input(args.text, args.user_id)
            if result:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("处理失败")
        elif args.mode == 'interactive':
            # 交互模式
            await system.interactive_mode()
        elif args.mode == 'text':
            # 文本处理模式
            if not args.input:
                print("文本模式需要指定输入内容 (--input)")
                return
            
            result = await system.process_text_input(args.input, args.user_id)
            if result:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("处理失败")
        elif args.mode == 'voice':
            # 语音处理模式
            if not args.input:
                print("语音模式需要指定音频文件路径 (--input)")
                return
            
            if not Path(args.input).exists():
                print(f"音频文件不存在: {args.input}")
                return
            
            result = await system.process_voice_file(args.input, args.user_id)
            if result:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print("处理失败")
    finally:
        await system.shutdown()


if __name__ == "__main__":
    asyncio.run(main()) 