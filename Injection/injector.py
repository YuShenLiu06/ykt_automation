#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JavaScript脚本注入模块 v1.1.0

功能:
- 将外部JS文件中的脚本代码注入到指定网页中
- 提供简洁的函数式接口
- 支持异步注入
- 支持超时控制(默认10秒)
- 返回脚本执行结果,包含success、message、error字段

作者: 幽浮喵
版本: 1.1.0
日期: 2026-01-09
"""

import logging
import time
import threading
from pathlib import Path
from typing import Optional, Dict, Any
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException


# ============ 版本信息 ============

__version__ = "1.1.0"


# ============ 日志管理器 ============

class InjectionLogger:
    """注入模块专用日志管理器"""
    
    def __init__(self, log_dir: str = './injection_logs'):
        """
        初始化日志管理器
        
        Args:
            log_dir: 日志目录路径
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # 创建日志文件名
        timestamp = time.strftime('%Y%m%d_%H%M%S')
        log_file = self.log_dir / f'injection_log_{timestamp}.txt'
        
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
        self.logger.info("JavaScript注入模块启动")
        self.logger.info(f"版本: {__version__}")
        self.logger.info("=" * 60)
    
    def info(self, message: str):
        """记录信息日志"""
        self.logger.info(message)
    
    def error(self, message: str, exc_info: bool = False):
        """
        记录错误日志
        
        Args:
            message: 错误信息
            exc_info: 是否包含异常堆栈
        """
        self.logger.error(message, exc_info=exc_info)
    
    def warning(self, message: str):
        """记录警告日志"""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """记录调试日志"""
        self.logger.debug(message)


# ============ 脚本管理器 ============

class ScriptManager:
    """脚本管理器 - 负责读取和管理JavaScript脚本"""
    
    def __init__(self, logger: InjectionLogger):
        """
        初始化脚本管理器
        
        Args:
            logger: 日志管理器
        """
        self.logger = logger
        self.script_cache: Dict[str, str] = {}
    
    def _resolve_script_path(self, script_path: str) -> Path:
        """
        解析脚本路径,支持相对路径和绝对路径
        
        Args:
            script_path: 脚本文件路径(可以是相对路径或绝对路径)
        
        Returns:
            Path: 解析后的绝对路径
        """
        script_file = Path(script_path)
        
        # 如果是相对路径,则相对于当前工作目录解析
        if not script_file.is_absolute():
            # 获取当前工作目录(injector.py所在目录)
            current_dir = Path.cwd()
            resolved_path = current_dir / script_path
            self.logger.debug(f"  解析相对路径: {script_path} -> {resolved_path}")
            return resolved_path
        else:
            # 绝对路径,直接使用
            self.logger.debug(f"  使用绝对路径: {script_path}")
            return script_file
    
    def load_script(self, script_path: str) -> str:
        """
        加载脚本文件
        
        Args:
            script_path: 脚本文件路径
        
        Returns:
            str: 脚本内容
        
        Raises:
            FileNotFoundError: 脚本文件不存在
            IOError: 读取脚本文件失败
        """
        # 解析路径
        script_file = self._resolve_script_path(script_path)
        
        # 检查文件是否存在
        if not script_file.exists():
            error_msg = f"脚本文件不存在: {script_path}"
            self.logger.error(error_msg)
            raise FileNotFoundError(error_msg)
        
        # 读取脚本内容
        try:
            with open(script_file, 'r', encoding='utf-8') as f:
                script_content = f.read()
            
            self.logger.info(f"✓ 脚本文件已加载: {script_file}")
            self.logger.debug(f"  脚本长度: {len(script_content)} 字符")
            
            return script_content
            
        except Exception as e:
            error_msg = f"读取脚本文件失败: {script_path}, 错误: {e}"
            self.logger.error(error_msg, exc_info=True)
            raise IOError(error_msg)


# ============ 浏览器管理器 ============

class BrowserManager:
    """浏览器管理器 - 负责创建和管理浏览器实例"""
    
    def __init__(self, width: int = 1920, height: int = 1080, logger: InjectionLogger = None):
        """
        初始化浏览器管理器
        
        Args:
            width: 浏览器窗口宽度
            height: 浏览器窗口高度
            logger: 日志管理器
        """
        self.width = width
        self.height = height
        self.logger = logger
        self.driver = None
    
    def start(self) -> webdriver.Chrome:
        """
        启动浏览器
        
        Returns:
            webdriver.Chrome: 浏览器驱动实例
        
        Raises:
            WebDriverException: 浏览器启动失败
        """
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
        if self.logger:
            self.logger.info("正在初始化浏览器驱动...")
        
        driver_started = False
        
        # 方法1: 尝试使用webdriver-manager自动下载
        try:
            if self.logger:
                self.logger.info("  → 尝试自动下载ChromeDriver...")
            
            from webdriver_manager.chrome import ChromeDriverManager
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            driver_started = True
            
            if self.logger:
                self.logger.info("  ✓ ChromeDriver已自动下载并启动")
                
        except Exception as e:
            if self.logger:
                self.logger.warning(f"  ⚠️  自动下载失败: {str(e)[:100]}")
            
            # 方法2: 尝试使用系统PATH中的chromedriver
            try:
                if self.logger:
                    self.logger.info("  → 尝试使用系统PATH中的ChromeDriver...")
                
                self.driver = webdriver.Chrome(options=chrome_options)
                driver_started = True
                
                if self.logger:
                    self.logger.info("  ✓ 使用系统ChromeDriver成功")
                    
            except Exception as e2:
                if self.logger:
                    self.logger.error(f"  ✗ 系统ChromeDriver也失败: {str(e2)[:100]}")
                
                raise WebDriverException("无法启动ChromeDriver,请检查上述解决方案")
        
        if not driver_started:
            raise WebDriverException("ChromeDriver初始化失败")
        
        # 设置页面加载超时
        self.driver.set_page_load_timeout(30)
        self.driver.set_script_timeout(30)
        
        # 打开空白页
        self.driver.get('about:blank')
        
        if self.logger:
            self.logger.info(f"✓ 浏览器已启动 (窗口大小: {self.width}x{self.height})")
        
        return self.driver
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
                if self.logger:
                    self.logger.info("✓ 浏览器已关闭")
            except Exception as e:
                if self.logger:
                    self.logger.warning(f"⚠️  浏览器关闭时出错: {e}")


# ============ 脚本注入器 ============

class ScriptInjector:
    """脚本注入器 - 负责将JavaScript脚本注入到网页中"""
    
    def __init__(self, logger: InjectionLogger):
        """
        初始化脚本注入器
        
        Args:
            logger: 日志管理器
        """
        self.logger = logger
        self.script_manager = ScriptManager(logger)
    
    def inject(
        self,
        driver: webdriver.Chrome,
        script_path: str,
        timeout: int = 10,
        wait_for_load: bool = True
    ) -> Dict[str, Any]:
        """
        注入JavaScript脚本到当前页面
        
        Args:
            driver: 浏览器驱动实例
            script_path: 脚本文件路径
            timeout: 脚本执行超时时间(秒),默认10秒
            wait_for_load: 是否等待页面加载完成
        
        Returns:
            Dict[str, Any]: 脚本执行结果,包含:
                - success: bool - 是否成功
                - message: str - 执行结果描述
                - error: Any - 错误对象(失败时)
        
        Raises:
            FileNotFoundError: 脚本文件不存在
            TimeoutException: 脚本执行超时
            WebDriverException: 注入失败
        """
        self.logger.info("开始注入脚本...")
        
        # 等待页面加载
        if wait_for_load:
            self.logger.info("  → 等待页面加载完成...")
            try:
                WebDriverWait(driver, timeout).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                self.logger.info("  ✓ 页面加载完成")
            except TimeoutException:
                self.logger.warning("  ⚠️  页面加载超时,继续注入...")
        
        # 加载脚本
        try:
            script_content = self.script_manager.load_script(script_path)
        except (FileNotFoundError, IOError) as e:
            self.logger.error(f"✗ 脚本加载失败: {e}")
            raise
        
        # 注入脚本(带超时控制)
        try:
            self.logger.info(f"  → 执行JavaScript脚本(超时:{timeout}s)...")
            
            # 使用threading.Timer实现超时控制
            result_container = {'result': None, 'error': None}
            timeout_occurred = False
            
            def timeout_handler():
                """超时处理函数"""
                nonlocal timeout_occurred, result_container
                timeout_occurred = True
                if result_container['result'] is None:
                    result_container['error'] = 'Timeout after 10s'
                    self.logger.warning(f"  ⚠️  脚本执行超时({timeout}s)")
            
            # 创建并启动定时器
            timer = threading.Timer(timeout, timeout_handler)
            timer.start()
            
            # 执行脚本
            try:
                result = driver.execute_script(script_content)
                result_container['result'] = result
                self.logger.info("  ✓ 脚本注入成功")
            except Exception as e:
                result_container['error'] = str(e)
                self.logger.error(f"  ✗ 脚本执行异常: {e}")
            
            # 取消定时器
            timer.cancel()
            
            # 处理结果
            if timeout_occurred and result_container['result'] is None:
                # 超时发生
                self.logger.warning(f"  ⚠️  脚本执行超时({timeout}s)")
                return {
                    'success': False,
                    'message': result_container['error'] or 'Timeout after 10s',
                    'error': result_container['error'],
                    'script_path': script_path,
                    'timestamp': time.time()
                }
            elif result_container['error'] is not None:
                # 执行出错
                self.logger.error(f"  ✗ 脚本执行失败: {result_container['error']}")
                return {
                    'success': False,
                    'message': result_container['error'],
                    'error': result_container['error'],
                    'script_path': script_path,
                    'timestamp': time.time()
                }
            else:
                # 执行成功
                result_value = result_container['result']
                
                # 检查返回值格式
                if isinstance(result_value, dict):
                    success = result_value.get('success', False)
                    message = result_value.get('message', '脚本执行完成')
                    error = result_value.get('error')
                    
                    if success:
                        self.logger.info(f"  ✓ 脚本执行成功: {message}")
                    else:
                        self.logger.error(f"  ✗ 脚本执行失败: {message}")
                        if error:
                            self.logger.error(f"     错误详情: {error}")
                    
                    return {
                        'success': success,
                        'message': message,
                        'error': error,
                        'script_path': script_path,
                        'timestamp': time.time()
                    }
                else:
                    # 兼容旧格式(非字典返回值)
                    self.logger.info("  ✓ 脚本注入成功")
                    return {
                        'success': True,
                        'result': result_value,
                        'script_path': script_path,
                        'timestamp': time.time()
                    }
            
        except Exception as e:
            error_msg = f"✗ 脚本注入过程异常: {e}"
            self.logger.error(error_msg)
            
            return {
                'success': False,
                'error': str(e),
                'script_path': script_path,
                'timestamp': time.time()
            }
    
    def inject_async(
        self,
        driver: webdriver.Chrome,
        script_path: str,
        timeout: int = 10,
        wait_for_load: bool = True
    ) -> Dict[str, Any]:
        """
        异步注入JavaScript脚本到当前页面
        
        Args:
            driver: 浏览器驱动实例
            script_path: 脚本文件路径
            timeout: 脚本执行超时时间(秒),默认10秒
            wait_for_load: 是否等待页面加载完成
            logger: 日志管理器,默认为None(不记录日志)
        
        Returns:
            Dict[str, Any]: 脚本执行结果,包含:
                - success: bool - 是否成功
                - message: str - 执行结果描述
                - error: Any - 错误对象(失败时)
                - async: bool - 是否异步执行
        
        Raises:
            FileNotFoundError: 脚本文件不存在
            TimeoutException: 脚本执行超时
            WebDriverException: 注入失败
        """
        self.logger.info("开始异步注入脚本...")
        
        # 等待页面加载
        if wait_for_load:
            self.logger.info("  → 等待页面加载完成...")
            try:
                WebDriverWait(driver, timeout).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                self.logger.info("  ✓ 页面加载完成")
            except TimeoutException:
                self.logger.warning("  ⚠️  页面加载超时,继续注入...")
        
        # 加载脚本
        try:
            script_content = self.script_manager.load_script(script_path)
        except (FileNotFoundError, IOError) as e:
            self.logger.error(f"✗ 脚本加载失败: {e}")
            raise
        
        # 异步注入脚本(带超时控制)
        try:
            self.logger.info(f"  → 异步执行JavaScript脚本(超时:{timeout}s)...")
            
            # 使用setTimeout实现异步执行
            async_script = f"""
            (function() {{
                return new Promise((resolve) => {{
                    setTimeout(() => {{
                        try {{
                            const result = (function() {{
                                {script_content}
                            }})();
                            resolve({{success: true, result: result}});
                        }} catch (e) {{
                            resolve({{success: false, error: e.toString()}});
                        }}
                    }}, 100);
                }});
            }})();
            """
            
            # 使用threading.Timer实现超时控制
            result_container = {'result': None, 'error': None}
            timeout_occurred = False
            
            def timeout_handler():
                """超时处理函数"""
                nonlocal timeout_occurred, result_container
                timeout_occurred = True
                if result_container['result'] is None:
                    result_container['error'] = 'Timeout after 10s'
                    self.logger.warning(f"  ⚠️  脚本异步执行超时({timeout}s)")
            
            # 创建并启动定时器
            timer = threading.Timer(timeout, timeout_handler)
            timer.start()
            
            # 执行异步脚本
            try:
                result = driver.execute_script(async_script)
                result_container['result'] = result
                self.logger.info("  ✓ 脚本异步注入成功")
            except Exception as e:
                result_container['error'] = str(e)
                self.logger.error(f"  ✗ 脚本异步执行异常: {e}")
            
            # 取消定时器
            timer.cancel()
            
            # 处理结果
            if timeout_occurred and result_container['result'] is None:
                # 超时发生
                self.logger.warning(f"  ⚠️  脚本异步执行超时({timeout}s)")
                return {
                    'success': False,
                    'message': result_container['error'] or 'Timeout after 10s',
                    'error': result_container['error'],
                    'script_path': script_path,
                    'timestamp': time.time(),
                    'async': True
                }
            elif result_container['error'] is not None:
                # 执行出错
                self.logger.error(f"  ✗ 脚本异步执行失败: {result_container['error']}")
                return {
                    'success': False,
                    'message': result_container['error'],
                    'error': result_container['error'],
                    'script_path': script_path,
                    'timestamp': time.time(),
                    'async': True
                }
            else:
                # 执行成功
                result_value = result_container['result']
                
                # 检查返回值格式
                if isinstance(result_value, dict):
                    success = result_value.get('success', False)
                    message = result_value.get('message', '脚本异步执行完成')
                    error = result_value.get('error')
                    
                    if success:
                        self.logger.info(f"  ✓ 脚本异步执行成功: {message}")
                    else:
                        self.logger.error(f"  ✗ 脚本异步执行失败: {message}")
                        if error:
                            self.logger.error(f"     错误详情: {error}")
                    
                    return {
                        'success': success,
                        'message': message,
                        'error': error,
                        'script_path': script_path,
                        'timestamp': time.time(),
                        'async': True
                    }
                else:
                    # 兼容旧格式(非字典返回值)
                    self.logger.info("  ✓ 脚本异步注入成功")
                    return {
                        'success': True,
                        'result': result_value,
                        'script_path': script_path,
                        'timestamp': time.time(),
                        'async': True
                    }
            
        except Exception as e:
            error_msg = f"✗ 脚本异步注入过程异常: {e}"
            self.logger.error(error_msg)
            
            return {
                'success': False,
                'error': str(e),
                'script_path': script_path,
                'timestamp': time.time(),
                'async': True
            }


# ============ 公共接口函数 ============

def inject_script(
    driver: webdriver.Chrome,
    script_path: str,
    timeout: int = 10,
    wait_for_load: bool = True,
    logger: Optional[InjectionLogger] = None
) -> Dict[str, Any]:
    """
    注入JavaScript脚本到当前页面(公共接口)
    
    Args:
        driver: 浏览器驱动实例
        script_path: 脚本文件路径
        timeout: 脚本执行超时时间(秒),默认10秒
        wait_for_load: 是否等待页面加载完成,默认True
        logger: 日志管理器,默认为None(不记录日志)
    
    Returns:
        Dict[str, Any]: 脚本执行结果,包含:
            - success: bool - 是否成功
            - message: str - 执行结果描述
            - error: Any - 错误对象(失败时)
            - script_path: str - 脚本路径
            - timestamp: float - 执行时间戳
    
    Raises:
        FileNotFoundError: 脚本文件不存在
        TimeoutException: 脚本执行超时
        WebDriverException: 注入失败
    
    Example:
        >>> from selenium import webdriver
        >>> from injector import inject_script
        >>> 
        >>> driver = webdriver.Chrome()
        >>> driver.get('https://example.com')
        >>> 
        >>> result = inject_script(driver, 'scripts/myscript.js')
        >>> if result['success']:
        >>>     print(f"✓ 脚本执行成功: {result['message']}")
        >>> else:
        >>>     print(f"✗ 脚本执行失败: {result['message']}")
        >>>     if result['error']:
        >>>     print(f"  错误详情: {result['error']}")
    """
    # 创建日志管理器
    if logger is None:
        logger = InjectionLogger()
    
    # 创建注入器
    injector = ScriptInjector(logger)
    
    # 注入脚本
    return injector.inject(driver, script_path, timeout, wait_for_load)


def inject_script_async(
    driver: webdriver.Chrome,
    script_path: str,
    timeout: int = 10,
    wait_for_load: bool = True,
    logger: Optional[InjectionLogger] = None
) -> Dict[str, Any]:
    """
    异步注入JavaScript脚本到当前页面(公共接口)
    
    Args:
        driver: 浏览器驱动实例
        script_path: 脚本文件路径
        timeout: 脚本执行超时时间(秒),默认10秒
        wait_for_load: 是否等待页面加载完成,默认True
        logger: 日志管理器,默认为None(不记录日志)
    
    Returns:
        Dict[str, Any]: 脚本执行结果,包含:
            - success: bool - 是否成功
            - message: str - 执行结果描述
            - error: Any - 错误对象(失败时)
            - script_path: str - 脚本路径
            - timestamp: float - 执行时间戳
            - async: bool - 是否异步执行
    
    Raises:
        FileNotFoundError: 脚本文件不存在
        TimeoutException: 脚本执行超时
        WebDriverException: 注入失败
    
    Example:
        >>> from selenium import webdriver
        >>> from injector import inject_script_async
        >>> 
        >>> driver = webdriver.Chrome()
        >>> driver.get('https://example.com')
        >>> 
        >>> result = inject_script_async(driver, 'scripts/myscript.js')
        >>> if result['success']:
        >>>     print(f"✓ 脚本异步执行成功: {result['message']}")
        >>> else:
        >>>     print(f"✗ 脚本异步执行失败: {result['message']}")
        >>> if result['error']:
        >>>     print(f"  错误详情: {result['error']}")
    """
    # 创建日志管理器
    if logger is None:
        logger = InjectionLogger()
    
    # 创建注入器
    injector = ScriptInjector(logger)
    
    # 异步注入脚本
    return injector.inject_async(driver, script_path, timeout, wait_for_load)


def create_browser(
    width: int = 1920,
    height: int = 1080,
    logger: Optional[InjectionLogger] = None
) -> webdriver.Chrome:
    """
    创建浏览器实例(公共接口)
    
    Args:
        width: 浏览器窗口宽度,默认1920
        height: 浏览器窗口高度,默认1080
        logger: 日志管理器,默认为None(不记录日志)
    
    Returns:
        webdriver.Chrome: 浏览器驱动实例
    
    Raises:
        WebDriverException: 浏览器启动失败
    
    Example:
        >>> from injector import create_browser
        >>> 
        >>> driver = create_browser(1920, 1080)
        >>> driver.get('https://example.com')
        >>> 
        >>> # 使用driver...
        >>> 
        >>> driver.quit()
    """
    # 创建日志管理器
    if logger is None:
        logger = InjectionLogger()
    
    # 创建浏览器管理器
    browser_manager = BrowserManager(width, height, logger)
    
    # 启动浏览器
    return browser_manager.start()


def get_version() -> str:
    """
    获取模块版本号
    
    Returns:
        str: 版本号
    
    Example:
        >>> from injector import get_version
        >>> print(get_version())
        1.1.0
    """
    return __version__
