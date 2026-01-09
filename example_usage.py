#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
雨课堂视频自动化 - 简单使用示例
这是一个快速上手示例，展示如何使用自动化脚本
"""

from ykt_video_automation import YKTVideoAutomation
import time


# ============ 示例1: 基础使用 ============

def example_1_basic():
    """示例1: 基础使用 - 仅获取未完成视频列表"""

    print("=" * 60)
    print("示例1: 获取未完成视频列表")
    print("=" * 60)

    # 你的雨课堂学习页面URL
    YKT_URL = "https://changjiang.yuketang.cn/v2/web/studentLog/你的课程ID"

    # 创建自动化实例
    automation = YKTVideoAutomation(headless=False)

    try:
        # 1. 打开页面
        print(f"\n🔍 正在打开页面...")
        automation.open_page(YKT_URL)

        # 2. 等待用户登录
        input("\n⚠️  请在浏览器中登录（如果需要），登录完成后按回车继续...")

        # 3. 获取未完成视频
        print("\n📊 正在扫描未完成的视频...")
        videos = automation.get_incomplete_videos()

        # 4. 显示结果
        if videos:
            print(f"\n✅ 找到 {len(videos)} 个未完成的视频:")
            for video in videos:
                print(f"   {video.index}. {video.name}")
                print(f"      状态: {video.status} | 得分: {video.score}")

            # 保存结果
            automation.save_results(videos)
            print("\n💾 结果已保存到 incomplete_videos.json")
        else:
            print("\n🎉 太棒了！所有视频都已完成！")

    except Exception as e:
        print(f"\n❌ 发生错误: {e}")

    finally:
        # 关闭浏览器
        automation.close()


# ============ 示例2: 自动打开视频 ============

def example_2_auto_open():
    """示例2: 自动打开所有未完成视频（不播放）"""

    print("=" * 60)
    print("示例2: 自动打开视频")
    print("=" * 60)

    YKT_URL = "https://changjiang.yuketang.cn/v2/web/studentLog/你的课程ID"

    automation = YKTVideoAutomation(headless=False)

    try:
        automation.open_page(YKT_URL)
        input("登录后按回车...")

        videos = automation.get_incomplete_videos()

        if not videos:
            print("没有未完成的视频！")
            return

        print(f"\n找到 {len(videos)} 个未完成视频")

        # 逐个打开视频
        for idx, video in enumerate(videos, 1):
            print(f"\n[{idx}/{len(videos)}] 打开: {video.name}")

            if automation.open_video(video):
                print("✓ 已打开")
                time.sleep(2)  # 停留2秒

                # 返回列表
                automation.back_to_list()
                time.sleep(1)

        print("\n✅ 完成！")

    finally:
        automation.close()


# ============ 示例3: 使用自动化接口 ============

def my_video_callback(driver, video, index):
    """
    你的自定义自动化逻辑
    这里是一个简单的示例：等待30秒后返回
    """
    print(f"\n📹 [{index}] 开始处理: {video.name}")

    # 等待视频加载
    time.sleep(3)

    # TODO: 在这里添加你的自动化逻辑
    # 例如：
    # - 查找播放按钮并点击
    # - 等待视频播放完成
    # - 检测播放进度
    # 等等

    # 简单示例：等待30秒
    print("⏳ 等待30秒（示例）...")
    time.sleep(30)

    print(f"✅ [{index}] 处理完成")

    return True  # 返回True继续处理下一个视频


def example_3_with_callback():
    """示例3: 使用自动化回调接口"""

    print("=" * 60)
    print("示例3: 使用自动化接口")
    print("=" * 60)

    YKT_URL = "https://changjiang.yuketang.cn/v2/web/studentLog/你的课程ID"

    automation = YKTVideoAutomation(headless=False)

    try:
        automation.open_page(YKT_URL)
        input("登录后按回车...")

        videos = automation.get_incomplete_videos()

        if not videos:
            print("没有未完成的视频！")
            return

        # 使用自动化接口批量处理
        results = automation.open_videos_automatically(
            videos=videos,
            video_callback=my_video_callback,  # 你的回调函数
            interval=3.0  # 每个视频间隔3秒
        )

        print(f"\n📊 处理结果:")
        print(f"   成功: {results['success']}/{results['total']}")

    finally:
        automation.close()


# ============ 主函数 ============

def main():
    """主函数 - 选择运行的示例"""

    print("\n" + "=" * 60)
    print("雨课堂视频自动化 - 使用示例")
    print("=" * 60)
    print("\n请选择示例:")
    print("1. 基础使用 - 仅获取未完成视频列表")
    print("2. 自动打开视频（不播放）")
    print("3. 使用自动化接口（需要自定义逻辑）")
    print("0. 退出")

    choice = input("\n请输入选项 (0-3): ").strip()

    if choice == '1':
        example_1_basic()
    elif choice == '2':
        example_2_auto_open()
    elif choice == '3':
        example_3_with_callback()
    elif choice == '0':
        print("👋 再见！")
    else:
        print("❌ 无效选项")


if __name__ == '__main__':
    main()
