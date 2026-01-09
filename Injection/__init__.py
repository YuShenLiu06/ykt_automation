"""
JavaScript脚本注入模块

提供简洁的函数式接口,用于将外部JS文件中的脚本代码注入到指定网页中。

主要功能:
- inject_script(): 同步注入JavaScript脚本
- inject_script_async(): 异步注入JavaScript脚本
- create_browser(): 创建浏览器实例
- get_version(): 获取模块版本号

使用示例:
    >>> from injector import inject_script, create_browser
    >>> 
    >>> # 创建浏览器
    >>> driver = create_browser()
    >>> 
    >>> # 打开网页
    >>> driver.get('https://example.com')
    >>> 
    >>> # 注入脚本
    >>> result = inject_script(driver, 'scripts/myscript.js')
    >>> 
    >>> if result['success']:
    >>>     print(f"脚本执行成功: {result['result']}")
    >>> else:
    >>>     print(f"脚本执行失败: {result['error']}")
    >>> 
    >>> # 关闭浏览器
    >>> driver.quit()

作者: 幽浮喵
版本: 1.0.0
"""

from .injector import (
    inject_script,
    inject_script_async,
    create_browser,
    get_version,
    InjectionLogger,
    ScriptManager,
    BrowserManager,
    ScriptInjector
)

__all__ = [
    'inject_script',
    'inject_script_async',
    'create_browser',
    'get_version',
    'InjectionLogger',
    'ScriptManager',
    'BrowserManager',
    'ScriptInjector',
    '__version__'
]

__version__ = "1.0.0"
