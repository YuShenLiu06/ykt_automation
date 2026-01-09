#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
雨课堂视频自动化工具 v0.12.8 (控制台命令版本)
基于交互式命令行的自动化工具

特性:
- 使用控制台命令替代UI注入
- 交互式命令循环
- Debug模式开关
- 详细的日志输出
- 友好的帮助界面
- 窗口切换方式处理视频页面(新标签页)
- 保留新窗口,不关闭已打开的视频页面
- 多重等待策略,适用于所有类型的视频页面
- 脚本文件化,从video_control.js读取执行脚本
- 【修复】v0.12.8: 混合方案智能窗口识别+URL验证,修复多窗口环境下注入错误地址的问题

作者: 幽浮喵
版本: 0.12.8
日期: 2026-01-09
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Optional
from dataclasses import dataclass
import sys
import os

# 添加当前目录的Injection子目录到Python路径,以便导入injector模块
current_dir = os.path.dirname(os.path.abspath(__file__))
injection_dir = os.path.join(current_dir, 'Injection')
sys.path.insert(0, injection_dir)

# 导入injector模块
from injector import inject_script


# ============ 数据类 ============

@dataclass
class VideoItem:
    """视频项数据类"""
    index: int  # 在列表中的索引(从1开始)
    name: str
    type: str
    status: str
    score: float


# ============ 全局变量 ============

debug_mode = False  # Debug模式开关


# ============ 日志管理器 ============

class LogManager:
    """日志管理器"""

    def __init__(self, log_dir: str = './logs'):
        """初始化日志管理器"""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # 创建日志文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = self.log_dir / f'execution_log_{timestamp}.txt'

        # 配置日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )

        self.logger = logging.getLogger(__name__)
        self.logger.info("=" * 60)
        self.logger.info("雨课堂自动化工具启动")
        self.logger.info("=" * 60)

    def info(self, message: str):
        """记录信息日志"""
        self.logger.info(message)
        if not debug_mode:
            self._safe_print(message)

    def error(self, message: str):
        """记录错误日志"""
        self.logger.error(message)
        self._safe_print(f"[ERROR] {message}")

    def warning(self, message: str):
        """记录警告日志"""
        self.logger.warning(message)
        self._safe_print(f"[WARN] {message}")

    def success(self, message: str):
        """记录成功日志"""
        self.logger.info(f"[SUCCESS] {message}")
        self._safe_print(f"[SUCCESS] {message}")
    
    def _safe_print(self, message: str):
        """安全打印,处理Unicode编码错误"""
        try:
            print(message)
        except UnicodeEncodeError:
            # 如果出现编码错误,使用ASCII兼容的字符
            safe_message = message.encode('gbk', errors='replace').decode('gbk')
            print(safe_message)

    def debug(self, message: str):
        """记录调试日志"""
        self.logger.debug(message)
        if debug_mode:
            print(f"  [DEBUG] {message}")


# ============ 脚本管理器 ============

class ScriptManager:
    """脚本管理器 - 负责读取和管理视频控制脚本"""

    def __init__(self, script_path: str = './video_control.js', logger: LogManager = None):
        """
        初始化脚本管理器

        Args:
            script_path: 脚本文件路径
            logger: 日志管理器
        """
        self.script_path = Path(script_path)
        self.logger = logger
        self.script_content = None
        self._load_script()

    def _load_script(self):
        """加载脚本文件"""
        try:
            if not self.script_path.exists():
                # 尝试在脚本目录下查找
                script_dir_path = Path(__file__).parent / self.script_path.name
                if script_dir_path.exists():
                    self.script_path = script_dir_path
                else:
                    raise FileNotFoundError(f"未找到脚本文件: {self.script_path}")

            with open(self.script_path, 'r', encoding='utf-8') as f:
                self.script_content = f.read()

            if self.logger:
                self.logger.info(f"[SUCCESS] 脚本文件已加载: {self.script_path}")
                self.logger.debug(f"  脚本长度: {len(self.script_content)} 字符")
            else:
                self._safe_print(f"[SUCCESS] 脚本文件已加载: {self.script_path}")

        except Exception as e:
            error_msg = f"[ERROR] 加载脚本文件失败: {e}"
            if self.logger:
                self.logger.error(error_msg)
            else:
                self._safe_print(error_msg)
            raise

    def get_script(self) -> str:
        """
        获取脚本内容

        Returns:
            str: 脚本内容
        """
        if self.script_content is None:
            raise RuntimeError("脚本未加载")
        return self.script_content

    def reload_script(self):
        """重新加载脚本文件"""
        self.logger.info("重新加载脚本文件...")
        self._load_script()
        self.logger.success("脚本重新加载完成")


# ============ 浏览器管理器 ============

class BrowserManager:
    """浏览器管理器"""

    def __init__(self, width: int = 1920, height: int = 1080):
        """初始化浏览器管理器"""
        self.width = width
        self.height = height
        self.driver = None

    def start(self):
        """启动浏览器"""
        chrome_options = Options()

        # 设置窗口大小
        chrome_options.add_argument(f'--window-size={self.width}x{self.height}')

        # 禁用自动化提示
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')

        # 禁用日志污染
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
        chrome_options.add_argument('--log-level=3')

        # 尝试创建驱动
        print("正在初始化浏览器驱动...")
        driver_started = False

        # 方法1: 尝试使用webdriver-manager自动下载
        try:
            print("  → 尝试自动下载ChromeDriver...")
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            driver_started = True
            print("  ✓ ChromeDriver已自动下载并启动")
        except Exception as e:
            print(f"  ⚠️  自动下载失败: {str(e)[:100]}")

            # 方法2: 尝试使用系统PATH中的chromedriver
            try:
                print("  → 尝试使用系统PATH中的ChromeDriver...")
                self.driver = webdriver.Chrome(options=chrome_options)
                driver_started = True
                print("  ✓ 使用系统ChromeDriver成功")
            except Exception as e2:
                print(f"  ✗ 系统ChromeDriver也失败: {str(e2)[:100]}")
                print("\n" + "="*60)
                print("❌ ChromeDriver启动失败!")
                print("请尝试以下方法:")
                print("1. 检查网络连接,确保能访问googlechromelabs.github.io")
                print("2. 手动下载ChromeDriver并放到系统PATH中")
                print("   下载地址: https://chromedriver.chromium.org/")
                print("3. 或将chromedriver.exe放到脚本同目录下")
                print("="*60)
                raise Exception("无法启动ChromeDriver,请检查上述解决方案")

        if not driver_started:
            raise Exception("ChromeDriver初始化失败")

        # 设置页面加载超时
        self.driver.set_page_load_timeout(30)
        self.driver.set_script_timeout(30)

        # 打开空白页
        self.driver.get('about:blank')

        print(f"✓ 浏览器已启动 (窗口大小: {self.width}x{self.height})")
        return self.driver

    def close(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
                print("✓ 浏览器已关闭")
            except:
                print("⚠️  浏览器关闭时出错")


# ============ 页面检测器 ============

class PageDetector:
    """页面检测器"""

    def __init__(self, driver, logger: LogManager):
        """初始化检测器"""
        self.driver = driver
        self.logger = logger

    def detect(self) -> Tuple[bool, str]:
        """
        检测当前页面

        Returns:
            (is_valid, message): 是否有效和检测结果消息
        """
        self.logger.info("开始检测页面...")

        # 1. 检查URL
        if not self._check_url():
            return (False, "URL不匹配，请导航到雨课堂页面")

        # 2. 检查关键元素
        if not self._check_elements():
            return (False, "未找到学习单元，请确保在课程页面")

        # 3. 双重验证通过
        return (True, "✓ 检测通过：当前页面有效")

    def _check_url(self) -> bool:
        """检查URL是否包含雨课堂域名"""
        try:
            current_url = self.driver.current_url
            self.logger.debug(f"检查URL: {current_url}")

            if 'changjiang.yuketang.cn' not in current_url:
                self.logger.warning(f"URL不匹配: {current_url}")
                return False
            self.logger.info("✓ URL匹配")
            return True
        except Exception as e:
            self.logger.error(f"URL检查失败: {e}")
            return False

    def _check_elements(self) -> bool:
        """检查页面是否包含关键元素"""
        try:
            self.logger.debug("查找.study-unit元素...")

            # 等待关键元素出现
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'study-unit'))
            )

            self.logger.info("✓ 找到学习单元元素")
            return True
        except:
            self.logger.warning("✗ 未找到.study-unit元素")
            return False


# ============ 视频提取器 ============

class VideoExtractor:
    """视频提取器"""

    def __init__(self, driver, logger: LogManager):
        """初始化提取器"""
        self.driver = driver
        self.logger = logger

    def extract(self) -> List[VideoItem]:
        """
        提取未完成的视频列表

        Returns:
            List[VideoItem]: 视频列表
        """
        self.logger.info("开始提取未完成的视频...")

        # 查找所有学习单元
        study_units = self.driver.find_elements(By.CLASS_NAME, 'study-unit')
        self.logger.info(f"找到 {len(study_units)} 个学习单元")

        incomplete_videos = []

        for index, unit in enumerate(study_units, 1):
            try:
                # 检查是否上锁
                if self._is_locked(unit):
                    if debug_mode:
                        self.logger.info(f"  ⏭️  跳过上锁单元 #{index}")
                    continue

                # 获取类型
                type_tag = unit.find_element(By.CLASS_NAME, 'leaf-flag')
                content_type = type_tag.text.strip()

                # 只处理视频类型
                if content_type != '视频':
                    continue

                # 获取名称
                name_element = unit.find_element(By.CLASS_NAME, 'name-text')
                name = name_element.text.strip()

                # 获取状态
                status_element = unit.find_element(
                    By.CSS_SELECTOR,
                    '.complete-td span:last-child'
                )
                status = status_element.text.strip()

                # 获取得分
                score = self._get_score(unit)

                # 检查是否已有得分
                if score is not None and score > 0:
                    if debug_mode:
                        self.logger.info(f"  ⏭️  跳过已有得分单元 #{index}: {name}")
                    continue

                # 检查是否已完成
                if self._is_completed(status):
                    if debug_mode:
                        self.logger.info(f"  ⏭️  跳过已完成单元 #{index}: {name}")
                    continue

                # 添加到未完成列表
                video_item = VideoItem(
                    index=index,
                    name=name,
                    type=content_type,
                    status=status,
                    score=score if score else 0.0
                )
                incomplete_videos.append(video_item)
                self.logger.info(f"  ✓ 找到未完成视频 #{index}: {name}")

            except Exception as e:
                self.logger.error(f"  ⚠️  处理单元 #{index} 时出错: {e}")
                continue

        self.logger.info(f"共发现 {len(incomplete_videos)} 个未完成视频")
        return incomplete_videos

    def _is_locked(self, unit_element) -> bool:
        """检查是否上锁"""
        try:
            lock_icon = unit_element.find_element(By.CLASS_NAME, 'icon--suo')
            return lock_icon is not None
        except:
            return False

    def _get_score(self, unit_element) -> Optional[float]:
        """获取得分"""
        try:
            score_element = unit_element.find_element(
                By.CSS_SELECTOR,
                '.score-td span[style*="font-weight: 500"]'
            )
            score_text = score_element.text.strip()
            return float(score_text)
        except:
            return None

    def _is_completed(self, status: str) -> bool:
        """检查是否已完成"""
        completed_statuses = ['已完成', '已读', '已提交', '已发言']
        return status in completed_statuses


# ============ 自动化执行器 ============

class AutomationExecutor:
    """自动化执行器 - 使用窗口切换方式"""

    def __init__(self, driver, logger: LogManager, script_manager: ScriptManager, script_path: str = None):
        """
        初始化执行器
        
        Args:
            driver: 浏览器驱动实例
            logger: 日志管理器
            script_manager: 脚本管理器
            script_path: 脚本文件路径,默认为None时使用配置文件中的路径
        """
        self.driver = driver
        self.logger = logger
        self.script_manager = script_manager
        # 使用传入的脚本路径,如果未传入则使用默认路径
        self.current_script_path = script_path if script_path else './injection_scripts/video_control.js'
        # v0.12.8: 跟踪已处理的视频URL,避免重复注入
        self.processed_urls = set()

    def execute(self, videos: List[VideoItem], study_units):
        """
        执行自动化

        Args:
            videos: 视频列表
            study_units: 一次性获取的学习单元元素列表
        """
        if not videos:
            print("✅ 所有视频都已完成！")
            return

        total = len(videos)
        success_count = 0
        error_count = 0

        # 保存主窗口句柄
        main_window = self.driver.current_window_handle
        self.logger.info(f"主窗口句柄: {main_window}")

        self.logger.info(f"开始执行自动化，共 {total} 个视频")

        try:
            for idx, video in enumerate(videos, 1):
                try:
                    print(f"\n[{idx}/{total}] 处理视频: {video.name}")
                    self.logger.info(f"[{idx}/{total}] 处理视频: {video.name}")

                    # 打开视频（使用窗口切换）
                    if self._open_video_by_window_switch(video, study_units, main_window):
                        success_count += 1
                        print(f"  ✓ 已完成")
                    else:
                        error_count += 1
                        print(f"  ✗ 失败")

                except Exception as e:
                    error_count += 1
                    self.logger.error(f"处理视频失败: {video.name}, 错误: {e}")
                    print(f"  ✗ 失败: {e}")

                    # 确保回到主窗口
                    try:
                        self.driver.switch_to.window(main_window)
                        time.sleep(1)
                    except:
                        pass
                    continue

            # 完成
            print(f"\n{'='*60}")
            print(f"执行完成: 成功 {success_count}/{total}")
            print(f"{'='*60}")
            self.logger.success(f"自动化执行完成: 成功 {success_count}, 失败 {error_count}")

        except Exception as e:
            self.logger.error(f"执行自动化时出错: {e}")
            print(f"✗ 执行出错: {e}")

    def _find_correct_video_window(self, main_window: str, timeout=3) -> Optional[str]:
        """
        智能查找正确的视频窗口（v0.12.8 - 混合方案）
        
        策略：
        1. 先通过窗口句柄识别新窗口
        2. 验证URL是否为视频页面
        3. 如果失败，遍历所有窗口查找
        
        Args:
            main_window: 主窗口句柄
            timeout: 等待新窗口的超时时间（秒）
            
        Returns:
            Optional[str]: 正确的窗口句柄，如果找不到则返回None
        """
        self.logger.info("  开始智能查找正确的视频窗口...")
        
        # 记录点击前的窗口句柄列表
        windows_before_click = set(self.driver.window_handles)
        self.logger.debug(f"  点击前窗口数: {len(windows_before_click)}")
        
        # 等待新窗口出现
        start_time = time.time()
        new_window = None
        
        while time.time() - start_time < timeout:
            current_windows = set(self.driver.window_handles)
            new_windows = current_windows - windows_before_click
            
            if new_windows:
                new_window = new_windows.pop()
                self.logger.info(f"  ✓ 检测到新窗口: {new_window[:16]}...")
                break
            
            time.sleep(0.1)
        
        if not new_window:
            self.logger.warning(f"  ⚠️  未检测到新窗口，尝试遍历查找...")
            # 如果没有新窗口，遍历所有窗口查找视频页面
            return self._find_video_window_by_url(main_window)
        
        # 切换到新窗口并验证URL
        try:
            self.driver.switch_to.window(new_window)
            time.sleep(0.3)
            
            new_url = self.driver.current_url if self.driver.current_url else ""
            self.logger.info(f"  新窗口URL: {new_url[:80] if new_url else 'None'}...")
            
            # 验证URL是否为视频页面
            video_keywords = ['video-student', 'video', 'play']
            is_video_page = any(keyword in new_url.lower() for keyword in video_keywords)
            
            # 检查是否已处理过这个URL
            url_key = self._extract_url_key(new_url)
            if url_key in self.processed_urls:
                self.logger.warning(f"  ⚠️  该URL已处理过: {url_key}")
                # 继续查找其他窗口
                return self._find_video_window_by_url(main_window)
            
            if is_video_page:
                self.logger.success(f"  ✓ 找到正确的视频窗口: {new_window[:16]}...")
                return new_window
            else:
                self.logger.warning(f"  ⚠️  新窗口URL不是视频页面，尝试遍历查找...")
                return self._find_video_window_by_url(main_window)
                
        except Exception as e:
            self.logger.error(f"  ✗ 验证新窗口失败: {e}")
            return self._find_video_window_by_url(main_window)
    
    def _find_video_window_by_url(self, main_window: str) -> Optional[str]:
        """
        通过URL遍历查找视频窗口（备用方案）
        
        Args:
            main_window: 主窗口句柄
            
        Returns:
            Optional[str]: 正确的窗口句柄，如果找不到则返回None
        """
        self.logger.debug("  开始遍历所有窗口查找视频页面...")
        
        video_keywords = ['video-student', 'video', 'play']
        all_windows = self.driver.window_handles
        
        # 记录所有窗口信息
        self.logger.info(f"  当前所有窗口数: {len(all_windows)}")
        for idx, window_handle in enumerate(all_windows, 1):
            try:
                self.driver.switch_to.window(window_handle)
                window_url = self.driver.current_url if self.driver.current_url else ""
                self.logger.info(f"    窗口{idx} [{window_handle[:16]}...]: {window_url[:60] if window_url else 'None'}...")
            except:
                pass
        
        # 查找视频页面
        for window_handle in all_windows:
            try:
                self.driver.switch_to.window(window_handle)
                time.sleep(0.2)
                
                window_url = self.driver.current_url if self.driver.current_url else ""
                
                # 检查是否为视频页面
                is_video_page = any(keyword in window_url.lower() for keyword in video_keywords)
                
                # 检查是否已处理过这个URL
                url_key = self._extract_url_key(window_url)
                if url_key in self.processed_urls:
                    self.logger.debug(f"    跳过已处理的URL: {url_key}")
                    continue
                
                if is_video_page and window_handle != main_window:
                    self.logger.success(f"  ✓ 通过URL找到视频窗口: {window_handle[:16]}...")
                    return window_handle
                    
            except Exception as e:
                self.logger.debug(f"    检查窗口 {window_handle[:16]}... 失败: {e}")
                continue
        
        self.logger.error(f"  ❌ 无法找到正确的视频窗口")
        return None
    
    def _extract_url_key(self, url: str) -> str:
        """
        从URL中提取唯一标识符（用于跟踪已处理的视频）
        
        Args:
            url: 完整URL
            
        Returns:
            str: URL的唯一标识符
        """
        if not url:
            return ""
        
        # 提取视频ID（通常是URL中的数字部分）
        import re
        match = re.search(r'/(\d+)/?$', url)
        if match:
            return match.group(1)
        
        # 如果没有匹配，返回URL的最后一部分
        parts = url.split('/')
        return parts[-1] if parts else ""
    
    def _wait_for_video_page(self, timeout=10):
        """
        等待视频页面加载（多重策略，提高通用性）

        使用多种等待条件，适用于不同类型的视频页面

        Args:
            timeout: 超时时间（秒）

        Returns:
            bool: 是否成功等待
        """
        # 策略1: 等待样例视频的ID 'video-box'
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.ID, 'video-box'))
            )
            self.logger.debug(f"  等待成功: video-box")
            return True
        except:
            self.logger.debug(f"  video-box未找到，尝试其他策略...")

        # 策略2: 等待播放器容器 'xt_player'
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'xtplayer'))
            )
            self.logger.debug(f"  等待成功: xtplayer")
            return True
        except:
            self.logger.debug(f"  xtplayer未找到，尝试其他策略...")

        # 策略3: 等待 video 标签
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, 'video'))
            )
            self.logger.debug(f"  等待成功: video标签")
            return True
        except:
            self.logger.debug(f"  video标签未找到，尝试其他策略...")

        # 策略4: 等待 iframe 标签（某些视频可能在iframe中）
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, 'iframe'))
            )
            self.logger.debug(f"  等待成功: iframe")
            return True
        except:
            self.logger.debug(f"  iframe未找到，使用最后策略...")

        # 策略5: 最基本的fallback - 等待body元素
        # 几乎所有页面都有body，这是最通用的等待条件
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )
            self.logger.debug(f"  等待成功: body元素（通用策略）")
            return True
        except:
            self.logger.error(f"  无法等待视频页面加载，所有策略都失败")
            return False

    def _execute_video_script(self) -> bool:
        """
        执行视频控制脚本（v0.12.8 - 添加driver窗口状态验证）

        Returns:
            bool: 是否执行成功
        """
        print(f"  → 执行视频控制脚本...")
        self.logger.info(f"  开始执行视频控制脚本")

        try:
            # v0.12.8: 在注入前验证driver当前窗口状态
            current_window = self.driver.current_window_handle
            current_url = self.driver.current_url if self.driver.current_url else ""
            self.logger.info(f"  [注入前] 当前窗口句柄: {current_window}")
            self.logger.info(f"  [注入前] 当前URL: {current_url[:80] if current_url else 'None'}...")
            
            # v0.12.6: 使用injector模块同步执行脚本,确保VideoControl接口创建完成
            script_path = self.current_script_path
            self.logger.debug(f"  脚本路径: {script_path}")

            # 调用injector模块的inject_script函数
            # 使用同步注入,超时0.5秒(500ms)
            result = inject_script(
                driver=self.driver,
                script_path=script_path,
                timeout=0.5,  # v0.12.6: 超时改为0.5秒
                wait_for_load=False  # 不等待页面加载,直接注入
            )
            
            # v0.12.8: 在注入后验证driver窗口状态
            after_window = self.driver.current_window_handle
            after_url = self.driver.current_url if self.driver.current_url else ""
            self.logger.info(f"  [注入后] 当前窗口句柄: {after_window}")
            self.logger.info(f"  [注入后] 当前URL: {after_url[:80] if after_url else 'None'}...")
            
            # v0.12.8: 检查窗口是否发生了意外切换
            if current_window != after_window:
                self.logger.warning(f"  ⚠️  检测到窗口切换: {current_window} -> {after_window}")
                self.logger.warning(f"  ⚠️  这可能导致脚本在错误的页面注入!")

            self.logger.debug(f"  脚本执行结果: {result}")

            # 检查返回值格式
            if isinstance(result, dict) and 'success' in result:
                success = result['success']
                message = result.get('message', '')
                error = result.get('error')

                if success:
                    # 脚本执行成功
                    print(f"  ✓ {message}")
                    self.logger.info(f"  ✓ 脚本执行成功: {message}")

                    # 验证VideoControl接口是否存在
                    try:
                        video_control_exists = self.driver.execute_script(
                            "return typeof window.VideoControl !== 'undefined';"
                        )
                        if video_control_exists:
                            print(f"  ✓ VideoControl接口已创建")
                            self.logger.info(f"  VideoControl接口已创建")
                        else:
                            print(f"  ⚠️  VideoControl接口未创建")
                            self.logger.warning(f"  VideoControl接口未创建")
                    except Exception as e:
                        self.logger.warning(f"  验证VideoControl接口失败: {e}")

                    return True
                else:
                    # 脚本执行失败
                    error_msg = f"✗ 脚本执行失败: {message}"
                    if error:
                        error_msg += f"\n  错误详情: {error}"
                    print(f"  {error_msg}")
                    self.logger.error(f"  {error_msg}")
                    return False
            else:
                # 兼容旧格式(非字典返回值)
                print(f"  ✓ 脚本已注入(旧格式)")
                self.logger.info(f"  脚本注入完成(旧格式)")
                return True

        except Exception as e:
            error_msg = f"  ✗ 脚本执行异常: {e}"
            self.logger.error(error_msg)
            print(error_msg)
            return False

    def _open_video_by_window_switch(self, video: VideoItem, study_units, main_window: str) -> bool:
        """
        通过窗口切换方式打开视频（v0.12.8 - 混合方案：智能窗口识别+URL验证）

        Args:
            video: 视频项
            study_units: 学习单元元素列表（之前获取的）
            main_window: 主窗口句柄

        Returns:
            bool: 是否成功处理
        """
        try:
            # 1. 在主窗口点击视频元素
            self.logger.debug(f"  当前在主窗口: {self.driver.current_window_handle}")
            self.logger.debug(f"  点击视频元素(索引: {video.index})")

            unit = study_units[video.index - 1]
            name_element = unit.find_element(By.CLASS_NAME, 'unit-name-td')
            name_element.click()

            # 2. v0.12.8修复: 使用智能窗口识别
            print(f"  → 等待页面加载...")
            self.logger.debug(f"  等待新窗口打开...")
            time.sleep(2)

            # 3. 使用智能窗口识别函数查找正确的视频窗口
            target_window = self._find_correct_video_window(main_window)
            
            if not target_window:
                self.logger.error(f"  ❌ 无法找到正确的视频窗口")
                return False
            
            # 4. 切换到目标窗口
            self.logger.info(f"  [切换前] 准备切换到窗口: {target_window}")
            self.driver.switch_to.window(target_window)
            time.sleep(0.5)
            
            # 5. 验证切换后的窗口状态
            actual_window = self.driver.current_window_handle
            actual_url = self.driver.current_url if self.driver.current_url else ""
            self.logger.info(f"  [切换后] 实际窗口句柄: {actual_window}")
            self.logger.info(f"  [切换后] 实际URL: {actual_url[:80] if actual_url else 'None'}...")
            
            if actual_window != target_window:
                self.logger.error(f"  ❌ 窗口切换失败! 期望: {target_window}, 实际: {actual_window}")
                return False
            
            if actual_window == main_window:
                self.logger.error(f"  ❌ 切换到了主窗口! 这会导致脚本在错误的页面注入!")
                return False
            
            # 6. 验证URL是否为视频页面
            video_keywords = ['video-student', 'video', 'play']
            is_video_page = any(keyword in actual_url.lower() for keyword in video_keywords)
            
            if not is_video_page:
                self.logger.warning(f"  ⚠️  目标窗口URL可能不是视频页面: {actual_url[:80]}...")
                self.logger.warning(f"  ⚠️  但仍尝试执行脚本")

            # 7. 记录已处理的URL
            url_key = self._extract_url_key(actual_url)
            if url_key:
                self.processed_urls.add(url_key)
                self.logger.debug(f"  已记录处理过的URL: {url_key}")

            # 8. 执行视频控制脚本
            print(f"  → 执行视频控制脚本...")
            self.logger.info(f"  开始执行视频控制脚本")
            script_success = self._execute_video_script()

            if not script_success:
                self.logger.error(f"  ✗ 脚本执行失败")
                return False

            # 9. 短暂等待，确保脚本完全加载
            time.sleep(1)

            # 10. 关闭提示框
            try:
                alert = self.driver.switch_to.alert
                alert.accept()
                self.logger.debug(f"  alert.accept()成功")
                print(f"  → 已关闭提示框")
            except:
                self.logger.warning(f"  提示框已关闭或不存在")
                print(f"  → 提示框已关闭")

            # 11. 返回主窗口（保留新窗口）
            print(f"  → 返回主窗口")
            self.logger.debug(f"  切换回主窗口...")
            self.driver.switch_to.window(main_window)
            self.logger.debug(f"  已返回主窗口（新窗口已保留）")

            # 12. 短暂等待
            time.sleep(1)

            self.logger.success(f"✓ 已处理: {video.name}")
            return True

        except Exception as e:
            self.logger.error(f"✗ 处理视频失败: {e}")
            
            # v0.12.6修复: 异常情况下使用增强的异常处理

            script_executed = False

            # 1. 记录当前状态
            try:
                all_windows = self.driver.window_handles
                current_window = self.driver.current_window_handle
                current_url = self.driver.current_url if self.driver.current_url else ""
                
                self.logger.error(f"  异常状态 - 窗口数: {len(all_windows)}, 当前窗口: {current_window}")
                self.logger.error(f"  异常状态 - 当前URL: {current_url[:80] if current_url else 'None'}...")
            except Exception as state_error:
                self.logger.error(f"  无法获取异常状态: {state_error}")

            # 2. 尝试在所有窗口中找到视频页面并执行脚本
            video_keywords = ['video', 'play', 'player', 'course', 'lesson']
            
            for window_handle in all_windows:
                try:
                    self.driver.switch_to.window(window_handle)
                    time.sleep(0.3)  # 切换后短暂等待
                    
                    window_url = self.driver.current_url if self.driver.current_url else ""
                    is_video_page = any(keyword in window_url.lower() for keyword in video_keywords)
                    
                    # 检查是否有video元素
                    has_video = False
                    try:
                        video_elements = self.driver.find_elements(By.TAG_NAME, 'video')
                        has_video = len(video_elements) > 0
                    except:
                        pass
                    
                    if is_video_page or has_video:
                        print(f"  → 在窗口 {window_handle[:16]}... 执行脚本...")
                        self.logger.info(f"  在窗口 {window_handle[:16]}... 执行脚本（URL: {window_url[:50] if window_url else 'None'}...）")
                        
                        # 执行脚本
                        self._execute_video_script()
                        script_executed = True
                        self.logger.success(f"  异常情况下脚本已执行")
                        break  # 找到视频页面后退出循环
                        
                except Exception as exec_error:
                    self.logger.debug(f"  在窗口 {window_handle[:16]}... 执行失败: {exec_error}")
                    continue

            # 3. 如果所有窗口都尝试失败，记录警告
            if not script_executed:
                self.logger.error(f"  ❌ 所有窗口都无法执行脚本")

            # 4. 返回主窗口
            try:
                print(f"  → 返回主窗口...")
                self.logger.info(f"  准备返回主窗口...")
                self.driver.switch_to.window(main_window)
                self.logger.info(f"  已返回主窗口")
            except Exception as switch_error:
                self.logger.error(f"  返回主窗口失败: {switch_error}")

            return False


# ============ 命令处理函数 ============

def cmd_detect(driver, logger: LogManager) -> bool:
    """命令: 检测当前页面"""
    print("\n检测当前页面...")

    detector = PageDetector(driver, logger)
    is_valid, message = detector.detect()

    print(message)
    return is_valid


def cmd_execute(driver, logger: LogManager, script_manager: ScriptManager, script_path: str = None):
    """
    命令: 执行自动化脚本
    
    Args:
        driver: 浏览器驱动实例
        logger: 日志管理器
        script_manager: 脚本管理器
        script_path: 脚本文件路径,默认为None时使用配置文件中的路径
    """
    print("\n开始执行自动化...")

    # 先检测页面
    if not cmd_detect(driver, logger):
        print("✗ 页面检测失败,无法执行脚本")
        return

    # 一次性获取所有学习单元元素
    print("获取学习单元列表...")
    study_units = driver.find_elements(By.CLASS_NAME, 'study-unit')
    print(f"找到 {len(study_units)} 个学习单元")

    # 提取未完成的视频
    extractor = VideoExtractor(driver, logger)
    videos = extractor.extract()

    if not videos:
        return

    # 执行自动化（传递study_units用于窗口切换,并传入脚本路径）
    executor = AutomationExecutor(driver, logger, script_manager, script_path)
    executor.execute(videos, study_units)


def cmd_list(driver, logger: LogManager):
    """命令: 列出所有未完成的视频"""
    print("\n提取未完成的视频...")

    extractor = VideoExtractor(driver, logger)
    videos = extractor.extract()

    if not videos:
        print("没有未完成的视频")
        return

    print(f"\n共 {len(videos)} 个未完成视频:")
    print("-" * 60)
    for video in videos:
        print(f"  #{video.index}: {video.name}")
    print("-" * 60)


def cmd_status(driver, logger: LogManager):
    """命令: 显示当前状态"""
    print("\n当前状态:")
    print("-" * 60)
    try:
        current_url = driver.current_url
        print(f"当前URL: {current_url}")
    except:
        print("当前URL: 无法获取")

    # 检查页面
    detector = PageDetector(driver, logger)
    is_valid, _ = detector.detect()

    print(f"页面状态: {'有效 ✓' if is_valid else '无效 ✗'}")
    print(f"Debug模式: {'开启' if debug_mode else '关闭'}")
    print("-" * 60)


def cmd_debug():
    """命令: 切换Debug模式"""
    global debug_mode
    debug_mode = not debug_mode
    mode = "开启" if debug_mode else "关闭"
    print(f"\n✓ Debug模式已{mode}")


def cmd_script(executor: AutomationExecutor):
    """命令: 查看当前脚本"""
    print("\n" + "=" * 60)
    print("当前脚本信息")
    print("=" * 60)
    print(f"脚本路径: {executor.current_script_path}")

    # 检查文件是否存在
    script_file = Path(executor.current_script_path)
    if not script_file.exists():
        print("⚠️  脚本文件不存在!")
        print("=" * 60)
        return

    print(f"文件大小: {script_file.stat().st_size} 字节")
    print(f"修改时间: {time.ctime(script_file.stat().st_mtime)}")

    # 显示脚本内容预览
    print("\n脚本内容预览(前20行):")
    print("-" * 60)
    try:
        with open(executor.current_script_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            for i, line in enumerate(lines[:20], 1):
                print(f"{i:3d}: {line.rstrip()}")

            if len(lines) > 20:
                print(f"\n... (共 {len(lines)} 行,显示前20行)")
    except Exception as e:
        print(f"✗ 读取脚本失败: {e}")

    print("-" * 60)


def cmd_change_script(executor: AutomationExecutor):
    """命令: 更改脚本路径"""
    print("\n" + "=" * 60)
    print("更改脚本路径")
    print("=" * 60)
    print(f"当前脚本路径: {executor.current_script_path}")
    print("\n请输入新的脚本路径:")
    print("(提示: 脚本文件应位于injection_scripts/目录)")
    print("(示例: ./Injection/injection_scripts/video_control.js)")

    new_path = input("新路径 (留空取消): ").strip()

    if not new_path:
        print("已取消更改")
        print("=" * 60)
        return

    # 检查文件是否存在
    script_file = Path(new_path)
    if not script_file.exists():
        print(f"✗ 文件不存在: {new_path}")
        print("=" * 60)
        return

    # 更新脚本路径
    executor.current_script_path = new_path
    print(f"✓ 脚本路径已更新为: {new_path}")
    
    # 尝试更新配置文件
    config_path = Path('./config.json')
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # 更新配置文件中的脚本路径
            if 'injection' not in config:
                config['injection'] = {}
            config['injection']['default_script'] = new_path
            
            # 保存配置文件
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            print(f"✓ 配置文件已更新: {config_path}")
        except Exception as e:
            print(f"⚠️  更新配置文件失败: {e}")
            print(f"  脚本路径已更新,但配置文件未保存")
    else:
        print(f"⚠️  配置文件不存在: {config_path}")
        print(f"  脚本路径已更新,但配置文件未保存")
    
    print("=" * 60)


def cmd_help():
    """命令: 显示帮助信息"""
    print("\n" + "=" * 60)
    print("雨课堂自动化工具 v0.12.6 - 命令帮助")
    print("=" * 60)
    print("\n可用命令:")
    print("  detect   - 检测当前页面是否有效")
    print("  execute  - 执行视频自动化脚本")
    print("  list     - 列出所有未完成的视频")
    print("  status   - 显示当前状态")
    print("  script   - 查看当前脚本信息")
    print("  changes   - 更改脚本路径")
    print("  debug    - 切换Debug模式(详细日志)")
    print("  help     - 显示此帮助信息")
    print("  quit     - 退出程序")
    print("\n使用示例:")
    print("  1. 在浏览器中导航到课程页面")
    print("  2. 在此处输入: detect")
    print("  3. 检测通过后输入: execute")
    print("  4. 等待自动处理完成")
    print("\n提示:")
    print("  - 输入命令后按回车执行")
    print("  - 使用 Ctrl+C 可以随时退出")
    print("  - 启用debug模式查看详细日志")
    print("  - 使用 'script' 命令查看当前脚本信息")
    print("  - 使用 'changes' 命令更改脚本路径")
    print("  - v0.12.7: 移除新窗口等待限制,使用智能窗口检测+URL验证,确保脚本在正确页面注入")
    print("=" * 60)


# ============ 主程序 ============

def main():
    """主函数"""
    print("=" * 60)
    print("雨课堂视频自动化工具 v0.12.6 (控制台命令版本)")
    print("=" * 60)

    # 初始化日志
    logger_manager = LogManager()
    logger = logger_manager.logger

    # 加载配置文件
    config_path = Path('./config.json')
    script_path = './Injection/injection_scripts/video_control.js'  # 默认路径
    
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                script_path = config.get('injection', {}).get('default_script', script_path)
                logger.info(f"✓ 已加载配置文件: {config_path}")
                logger.info(f"  脚本路径: {script_path}")
        except Exception as e:
            logger.warning(f"加载配置文件失败: {e}, 使用默认路径")
            print(f"⚠️  加载配置文件失败: {e}, 使用默认路径")
    else:
        logger.warning(f"配置文件不存在: {config_path}, 使用默认路径")
        print(f"⚠️  配置文件不存在: {config_path}, 使用默认路径")

    # 初始化脚本管理器
    try:
        script_manager = ScriptManager(script_path, logger_manager)
    except Exception as e:
        print(f"\n✗ 脚本管理器初始化失败: {e}")
        print(f"  脚本路径: {script_path}")
        print("请确保脚本文件存在")
        return

    # 初始化浏览器
    browser_manager = BrowserManager()
    driver = browser_manager.start()

    print("\n" + "=" * 60)
    print("系统已就绪！")
    print("=" * 60)

    # 显示帮助信息
    cmd_help()

    # 初始化全局executor实例,供所有命令共享
    executor = AutomationExecutor(driver, logger_manager, script_manager, script_path)
    logger.info(f"✓ Executor脚本路径已设置为: {script_path}")

    try:
        # 进入命令循环
        while True:
            try:
                cmd = input("\n命令 > ").strip().lower()

                if not cmd:
                    continue

                if cmd == 'detect':
                    cmd_detect(driver, logger_manager)
                elif cmd == 'execute':
                    cmd_execute(driver, logger_manager, script_manager, script_path)
                elif cmd == 'list':
                    cmd_list(driver, logger_manager)
                elif cmd == 'status':
                    cmd_status(driver, logger_manager)
                elif cmd == 'script':
                    # 使用全局executor实例查看脚本
                    cmd_script(executor)
                elif cmd == 'changes':
                    # 使用全局executor实例更改脚本路径
                    cmd_change_script(executor)
                elif cmd == 'debug':
                    cmd_debug()
                elif cmd == 'help':
                    cmd_help()
                elif cmd in ['quit', 'exit', 'q']:
                    print("\n退出程序...")
                    break
                else:
                    print(f"✗ 未知命令: {cmd}")
                    print("  输入 'help' 查看可用命令")

            except KeyboardInterrupt:
                print("\n\n用户中断,退出程序...")
                break

            except Exception as e:
                print(f"✗ 命令执行出错: {e}")
                logger.error(f"命令执行出错: {e}")

    finally:
        # 清理
        logger.info("正在关闭...")
        browser_manager.close()
        logger.info("程序已退出")


if __name__ == '__main__':
    main()
