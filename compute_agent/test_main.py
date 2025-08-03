"""
Compute Agent 交互式测试程序
允许用户通过输入文本的方式来测试compute_agent的各种功能
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, Optional
from pathlib import Path
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from compute_agent_main import ComputeAgentMain, ComputeTask, ComputeResult

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_compute_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class InteractiveComputeAgentTester:
    """交互式Compute Agent测试器"""
    
    def __init__(self):
        """初始化测试器"""
        self.agent = None
        self.test_results = []
        
    async def initialize_agent(self):
        """初始化Compute Agent"""
        try:
            self.agent = ComputeAgentMain(
                phone_agent_url="http://localhost:8000",
                output_dir="test_outputs",
                enable_browser=True,
                enable_system_ops=True
            )
            logger.info("Compute Agent 初始化成功")
            return True
        except Exception as e:
            logger.error(f"Compute Agent 初始化失败: {e}")
            return False
    
    def print_help(self):
        """打印帮助信息"""
        print("\n" + "="*60)
        print("Compute Agent 交互式测试器 (AI增强版)")
        print("="*60)
        print("支持的自然语言指令:")
        print()
        print("🌐 浏览器操作:")
        print("   - '打开github' (自动保存网页信息到文件)")
        print("   - '访问google' (自动保存网页信息到文件)")
        print("   - '打开百度' (自动保存网页信息到文件)")
        print("   - '截图www.baidu.com'")
        print("   - '提取网页内容https://www.github.com'")
        print("   - '获取百度网站的选项'")
        print("   - '分析github的菜单'")
        print("   - '提取百度下拉菜单'")
        print("   - '查看github的按钮'")
        print("   - '获取百度网站的链接'")
        print()
        print("💻 系统操作:")
        print("   - '系统关机'")
        print("   - '重启电脑'")
        print("   - '查看系统信息'")
        print()
        print("📁 文件操作:")
        print("   - '查看当前目录'")
        print("   - '创建文件夹test'")
        print("   - '搜索文件*.txt'")
        print("   - '删除文件test.txt'")
        print()
        print("🌍 网络操作:")
        print("   - 'ping 8.8.8.8'")
        print("   - '测试网络连接'")
        print("   - '查看网络信息'")
        print()
        print("🔧 控制命令:")
        print("   - 'help' 或 'h' - 显示帮助")
        print("   - 'status' - 查看系统状态")
        print("   - 'results' - 查看测试结果")
        print("   - 'clear' - 清空测试结果")
        print("   - 'quit' 或 'exit' - 退出程序")
        print()
        print("💡 AI功能特性:")
        print("   - 支持自然语言理解")
        print("   - 自动识别操作类型")
        print("   - 智能提取目标参数")
        print("   - 高置信度分析结果")
        print("="*60)
    
    def print_status(self):
        """打印系统状态"""
        if not self.agent:
            print("Compute Agent 未初始化")
            return
        
        status = self.agent.get_status()
        print("\n" + "="*40)
        print("系统状态:")
        print(f"运行状态: {'运行中' if status['is_running'] else '已停止'}")
        print(f"任务队列: {status['queue_size']} 个任务")
        print(f"已完成任务: {status['completed_tasks']} 个")
        print("\n模块状态:")
        for module, enabled in status['modules'].items():
            print(f"  {module}: {'启用' if enabled else '禁用'}")
        print("="*40)
    
    def print_results(self):
        """打印测试结果"""
        if not self.test_results:
            print("暂无测试结果")
            return
        
        print(f"\n测试结果 (共 {len(self.test_results)} 个):")
        print("="*60)
        
        for i, result in enumerate(self.test_results, 1):
            print(f"\n{i}. 任务ID: {result['task_id']}")
            print(f"   描述: {result['description']}")
            print(f"   类型: {result['task_type']}")
            print(f"   状态: {'成功' if result['success'] else '失败'}")
            print(f"   执行时间: {result['execution_time']:.2f}秒")
            
            if result['success']:
                print(f"   结果: {json.dumps(result['result_data'], ensure_ascii=False, indent=2)}")
            else:
                print(f"   错误: {result['error_message']}")
            print("-" * 40)
    
    def clear_results(self):
        """清空测试结果"""
        self.test_results.clear()
        print("测试结果已清空")
    
    async def process_command(self, command: str) -> Optional[Dict[str, Any]]:
        """处理用户命令"""
        command = command.strip()
        
        if not command:
            return None
        
        # 处理特殊命令
        if command.lower() in ['help', 'h']:
            self.print_help()
            return None
        elif command.lower() == 'status':
            self.print_status()
            return None
        elif command.lower() == 'results':
            self.print_results()
            return None
        elif command.lower() == 'clear':
            self.clear_results()
            return None
        elif command.lower() in ['quit', 'exit', 'q']:
            return {"action": "quit"}
        
        # 创建任务需求
        requirement = {
            'content': command,
            'priority': 3,
            'timestamp': time.time()
        }
        
        try:
            # 执行任务
            result = await self.agent.process_requirement(requirement)
            
            # 保存结果
            test_result = {
                'task_id': result.task_id,
                'description': command,
                'task_type': self._analyze_task_type(command),
                'success': result.success,
                'result_data': result.result_data,
                'execution_time': result.execution_time,
                'error_message': result.error_message
            }
            
            self.test_results.append(test_result)
            
            # 显示结果
            print(f"\n任务执行完成!")
            print(f"任务ID: {result.task_id}")
            print(f"执行时间: {result.execution_time:.2f}秒")
            
            if result.success:
                print("状态: 成功")
                print("结果:")
                print(json.dumps(result.result_data, ensure_ascii=False, indent=2))
            else:
                print("状态: 失败")
                print(f"错误: {result.error_message}")
            
            return test_result
            
        except Exception as e:
            error_result = {
                'task_id': f"error_{int(time.time() * 1000)}",
                'description': command,
                'task_type': 'error',
                'success': False,
                'result_data': {},
                'execution_time': 0,
                'error_message': str(e)
            }
            
            self.test_results.append(error_result)
            print(f"\n任务执行失败: {e}")
            return error_result
    
    def _analyze_task_type(self, command: str) -> str:
        """分析任务类型"""
        command_lower = command.lower()
        
        if any(keyword in command_lower for keyword in ['系统', '进程', '服务', '关机', '重启', '睡眠']):
            return 'system'
        elif any(keyword in command_lower for keyword in ['文件', '文件夹', '创建', '删除', '搜索', '目录']):
            return 'file'
        elif any(keyword in command_lower for keyword in ['网络', '连接', 'ping', 'ip']):
            return 'network'
        elif any(keyword in command_lower for keyword in ['网页', '网站', '浏览器', '截图', '访问']):
            return 'browser'
        else:
            return 'custom'
    
    async def save_results_to_file(self, filename: str = None):
        """保存测试结果到文件"""
        if not self.test_results:
            print("暂无测试结果可保存")
            return
        
        if filename is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"test_results_{timestamp}.json"
        
        filepath = Path("test_outputs") / filename
        filepath.parent.mkdir(exist_ok=True)
        
        results_data = {
            'timestamp': time.time(),
            'total_tests': len(self.test_results),
            'successful_tests': len([r for r in self.test_results if r['success']]),
            'failed_tests': len([r for r in self.test_results if not r['success']]),
            'results': self.test_results
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, ensure_ascii=False, indent=2)
        
        print(f"测试结果已保存到: {filepath}")
    
    async def run_interactive_session(self):
        """运行交互式会话"""
        print("正在初始化 Compute Agent...")
        
        if not await self.initialize_agent():
            print("初始化失败，程序退出")
            return
        
        print("初始化成功!")
        self.print_help()
        
        while True:
            try:
                # 获取用户输入
                command = input("\n请输入命令 (输入 'help' 查看帮助): ").strip()
                
                if not command:
                    continue
                
                # 处理命令
                result = await self.process_command(command)
                
                if result and result.get('action') == 'quit':
                    break
                    
            except KeyboardInterrupt:
                print("\n\n收到中断信号，正在退出...")
                break
            except EOFError:
                print("\n\n输入结束，正在退出...")
                break
            except Exception as e:
                print(f"\n处理命令时出错: {e}")
        
        # 保存结果
        if self.test_results:
            save = input("\n是否保存测试结果? (y/n): ").strip().lower()
            if save in ['y', 'yes', '是']:
                await self.save_results_to_file()
        
        print("程序退出")


async def main():
    """主函数"""
    tester = InteractiveComputeAgentTester()
    await tester.run_interactive_session()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"程序运行出错: {e}")
        logger.error(f"程序运行出错: {e}") 