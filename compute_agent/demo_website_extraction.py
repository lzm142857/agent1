"""
网站信息提取功能演示
"""

import asyncio
import logging
import os
from compute_agent_main import ComputeAgentMain

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def demo_website_extraction():
    """演示网站信息提取功能"""
    
    print("🌐 网站信息提取功能演示")
    print("=" * 50)
    
    # 创建计算代理实例
    agent = ComputeAgentMain(
        phone_agent_url="http://localhost:8000",
        output_dir="outputs",
        enable_browser=True,
        enable_system_ops=True
    )
    
    try:
        # 演示网站列表
        demo_sites = [
            {
                "name": "百度",
                "url": "https://www.baidu.com",
                "description": "中国最大的搜索引擎"
            },
            {
                "name": "GitHub",
                "url": "https://www.github.com",
                "description": "全球最大的代码托管平台"
            },
            {
                "name": "Google",
                "url": "https://www.google.com",
                "description": "全球最大的搜索引擎"
            }
        ]
        
        for i, site in enumerate(demo_sites, 1):
            print(f"\n📊 演示 {i}: 提取 {site['name']} 网站信息")
            print(f"   URL: {site['url']}")
            print(f"   描述: {site['description']}")
            print("-" * 40)
            
            try:
                # 提取网站信息
                result = await agent.extract_and_save_website_info(site['url'])
                
                if result.get('success'):
                    print(f"✅ 成功提取 {site['name']} 网站信息")
                    print(f"   📁 保存文件: {result.get('saved_file')}")
                    print(f"   💬 消息: {result.get('message')}")
                    
                    # 显示提取的统计信息
                    if result.get('page_options', {}).get('success'):
                        options = result['page_options']['options']
                        print(f"   📊 提取统计:")
                        print(f"      - 链接数量: {len(options.get('links', []))}")
                        print(f"      - 按钮数量: {len(options.get('buttons', []))}")
                        print(f"      - 表单数量: {len(options.get('forms', []))}")
                        print(f"      - 下拉菜单数量: {len(options.get('select_options', []))}")
                        print(f"      - 导航项数量: {len(options.get('navigation', []))}")
                    
                    # 显示页面基本信息
                    if result.get('page_options', {}).get('success'):
                        page_info = result['page_options']['options'].get('page_info', {})
                        if page_info.get('title'):
                            print(f"   📝 页面标题: {page_info['title']}")
                    
                else:
                    print(f"❌ 提取 {site['name']} 网站信息失败")
                    print(f"   🔍 错误: {result.get('error')}")
                
            except Exception as e:
                print(f"❌ 处理 {site['name']} 时出错: {e}")
            
            # 等待一下再进行下一个演示
            if i < len(demo_sites):
                print(f"⏳ 等待 3 秒后进行下一个演示...")
                await asyncio.sleep(3)
        
        print(f"\n🎉 所有演示完成！")
        print(f"📁 提取的文件保存在: {os.path.abspath('outputs')} 目录中")
        
        # 显示生成的文件
        output_dir = "outputs"
        if os.path.exists(output_dir):
            files = [f for f in os.listdir(output_dir) if f.endswith('.txt')]
            if files:
                print(f"📄 生成的文件:")
                for file in files:
                    file_path = os.path.join(output_dir, file)
                    file_size = os.path.getsize(file_path)
                    print(f"   - {file} ({file_size} 字节)")
        
    except Exception as e:
        logger.error(f"演示过程中出错: {e}")
        print(f"❌ 演示过程中出错: {e}")
    finally:
        # 关闭代理
        await agent.stop()


async def demo_natural_language():
    """演示自然语言指令处理"""
    
    print("\n🤖 自然语言指令处理演示")
    print("=" * 50)
    
    # 创建计算代理实例
    agent = ComputeAgentMain(
        phone_agent_url="http://localhost:8000",
        output_dir="outputs",
        enable_browser=True,
        enable_system_ops=True
    )
    
    try:
        # 自然语言指令列表
        natural_instructions = [
            "打开百度网站并读取其中的信息和按钮",
            "提取GitHub网站信息并保存到文件",
            "分析Google网站信息"
        ]
        
        for i, instruction in enumerate(natural_instructions, 1):
            print(f"\n💬 指令 {i}: {instruction}")
            print("-" * 40)
            
            try:
                # 处理自然语言指令
                task_data = {
                    "content": instruction,
                    "priority": 5
                }
                
                result = await agent.process_requirement(task_data)
                
                if result.success:
                    print(f"✅ 指令处理成功")
                    print(f"   💬 结果: {result.result_data.get('message', 'N/A')}")
                    
                    if result.result_data.get('saved_file'):
                        print(f"   📁 保存文件: {result.result_data['saved_file']}")
                else:
                    print(f"❌ 指令处理失败")
                    print(f"   🔍 错误: {result.error_message}")
                
            except Exception as e:
                print(f"❌ 处理指令时出错: {e}")
            
            # 等待一下再进行下一个指令
            if i < len(natural_instructions):
                print(f"⏳ 等待 2 秒后处理下一个指令...")
                await asyncio.sleep(2)
        
        print(f"\n🎉 自然语言指令处理演示完成！")
        
    except Exception as e:
        logger.error(f"自然语言指令演示过程中出错: {e}")
        print(f"❌ 自然语言指令演示过程中出错: {e}")
    finally:
        # 关闭代理
        await agent.stop()


if __name__ == "__main__":
    print("选择演示模式:")
    print("1. 网站信息提取演示")
    print("2. 自然语言指令处理演示")
    print("3. 完整演示")
    
    choice = input("请输入选择 (1, 2, 或 3): ").strip()
    
    if choice == "1":
        asyncio.run(demo_website_extraction())
    elif choice == "2":
        asyncio.run(demo_natural_language())
    elif choice == "3":
        asyncio.run(demo_website_extraction())
        asyncio.run(demo_natural_language())
    else:
        print("无效选择，运行完整演示...")
        asyncio.run(demo_website_extraction())
        asyncio.run(demo_natural_language()) 