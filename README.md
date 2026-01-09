# 雨课堂视频自动化工具

一个基于Python和Selenium的雨课堂视频自动化工具，通过JavaScript注入实现视频的自动打开和播放控制。

## 项目简介

本项目是一个专为雨课堂平台设计的自动化工具，旨在帮助用户自动处理未完成的视频课程。通过智能的页面检测、窗口管理和脚本注入技术，实现视频的批量处理和自动播放。

## 功能特性

- ✅ **交互式命令行界面**：提供友好的命令行交互体验
- 🔍 **智能页面检测**：自动检测当前页面是否为有效的雨课堂课程页面
- 📋 **视频列表提取**：自动扫描并提取所有未完成的视频课程
- 🎯 **精准窗口管理**：使用窗口切换方式处理视频页面，避免多窗口环境下的注入错误
- 📜 **脚本化控制**：通过JavaScript注入实现视频的自动播放控制
- 🔄 **多重重试策略**：采用多种等待策略，适用于不同类型的视频页面
- 📊 **详细日志记录**：完整的日志输出，便于调试和问题追踪
- 🐛 **Debug模式**：支持Debug模式开关，便于开发调试
- ⚙️ **灵活配置**：支持通过配置文件自定义各项参数

## 安装说明

### 环境要求

- Python 3.7 或更高版本
- Chrome 浏览器（推荐使用最新版本）
- 稳定的网络连接

### 安装步骤

1. **克隆或下载项目**
   ```bash
   git clone <项目地址>
   cd @Scripts
   ```

2. **安装Python依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **安装ChromeDriver**
   
   程序会自动尝试下载和管理ChromeDriver，首次运行时会自动完成安装。

   如果自动安装失败，可以手动下载：
   - 访问：https://chromedriver.chromium.org/
   - 下载与Chrome浏览器版本匹配的ChromeDriver
   - 将chromedriver.exe放到系统PATH中或脚本同目录下

## 使用方法

### 基础使用

1. **运行主程序**
   ```bash
   python ykt_automation.py
   ```

2. **在浏览器中登录**
   
   程序启动后会自动打开浏览器，请在浏览器中登录雨课堂账号。

3. **使用命令行交互**
   
   程序提供以下命令：
   - `detect` - 检测当前页面是否有效
   - `execute` - 执行视频自动化脚本
   - `list` - 列出所有未完成的视频
   - `status` - 显示当前状态
   - `script` - 查看当前脚本信息
   - `changes` - 更改脚本路径
   - `debug` - 切换Debug模式
   - `help` - 显示帮助信息
   - `quit` - 退出程序

### 使用示例

#### 示例1：获取未完成视频列表

```bash
python ykt_automation.py
# 在浏览器中导航到课程页面
# 输入: detect
# 输入: list
```

#### 示例2：自动执行视频自动化

```bash
python ykt_automation.py
# 在浏览器中导航到课程页面并登录
# 输入: detect
# 输入: execute
# 等待自动处理完成
```

#### 示例3：使用Python API（高级用户）

参考 `example_usage.py` 文件，了解如何将自动化功能集成到自己的Python脚本中。

```python
from ykt_automation import YKTVideoAutomation

# 创建自动化实例
automation = YKTVideoAutomation(headless=False)

# 打开页面
automation.open_page("https://changjiang.yuketang.cn/v2/web/studentLog/你的课程ID")

# 获取未完成视频
videos = automation.get_incomplete_videos()

# 自动打开视频
for video in videos:
    if automation.open_video(video):
        print(f"已打开: {video.name}")
```

## 配置说明

配置文件 `config.json` 允许自定义各项参数：

```json
{
  "base_url": "https://changjiang.yuketang.cn",
  "courses": [
    {
      "name": "课程名称",
      "url": "课程URL",
      "enabled": true
    }
  ],
  "browser": {
    "width": 1920,
    "height": 1080,
    "headless": false
  },
  "automation": {
    "interval": 3.0,
    "error_handling": "skip",
    "save_log": true
  },
  "injection": {
    "timeout": 30,
    "wait_for_load": true,
    "default_script": "./Injection/injection_scripts/video_control.js"
  }
}
```

### 配置项说明

- `base_url`: 雨课堂基础URL
- `courses`: 课程列表配置
  - `name`: 课程名称
  - `url`: 课程完整URL
  - `enabled`: 是否启用该课程
- `browser`: 浏览器配置
  - `width`: 浏览器窗口宽度
  - `height`: 浏览器窗口高度
  - `headless`: 是否使用无头模式（后台运行）
- `automation`: 自动化配置
  - `interval`: 视频处理间隔（秒）
  - `error_handling`: 错误处理策略（skip/stop）
  - `save_log`: 是否保存日志文件
- `injection`: 注入脚本配置
  - `timeout`: 注入超时时间（秒）
  - `wait_for_load`: 是否等待页面加载完成
  - `default_script`: 默认脚本路径

## 项目结构

```
@Scripts/
├── ykt_automation.py          # 主程序文件
├── example_usage.py             # 使用示例
├── config.json                 # 配置文件
├── requirements.txt             # Python依赖
├── README.md                  # 项目说明文档（本文件）
└── Injection/                 # JavaScript注入模块
    ├── injector.py              # 注入器核心模块
    ├── injection_scripts/        # 注入脚本
    │   └── video_control.js    # 视频控制脚本
    └── requirements_injector.txt # 注入模块依赖
```

## 常见问题

### 1. ChromeDriver启动失败

**问题**：程序提示"ChromeDriver启动失败"

**解决方案**：
- 检查网络连接，确保能访问googlechromelabs.github.io
- 手动下载ChromeDriver并放到系统PATH中
- 或将chromedriver.exe放到脚本同目录下

### 2. 页面检测失败

**问题**：程序提示"页面检测失败"

**解决方案**：
- 确保在雨课堂课程页面
- 检查页面URL是否包含"changjiang.yuketang.cn"
- 刷新页面后重新检测

### 3. 视频注入失败

**问题**：脚本注入失败或视频未自动播放

**解决方案**：
- 启用Debug模式查看详细日志：输入`debug`命令
- 检查脚本文件路径是否正确
- 确认视频页面已完全加载

### 4. 多窗口环境问题

**问题**：在多窗口环境下注入失败

**解决方案**：
- 程序已采用智能窗口识别+URL验证的混合方案
- 确保在主窗口操作，不要手动关闭新窗口
- 启用Debug模式查看窗口切换日志

## 技术栈

- **Python 3.7+**：主要编程语言
- **Selenium**：浏览器自动化框架
- **ChromeDriver**：Chrome浏览器驱动
- **JavaScript**：前端脚本注入

## 版本历史

当前版本：v1.0.0

详细更新日志请查看 [CHANGELOG.md](CHANGELOG.md)

## 贡献指南

欢迎提交Issue和Pull Request！

在提交前请确保：
1. 代码符合PEP 8规范
2. 添加必要的注释和文档字符串
3. 测试通过后再提交
4. 更新相关文档

## 许可证

本项目仅供学习和研究使用。

## 联系方式

如有问题或建议，欢迎通过以下方式联系：

- 提交Issue
- 发送邮件

## 致谢

感谢所有为本项目做出贡献的开发者和用户！

---

**注意**：本工具仅用于辅助学习，请合理使用，遵守雨课堂平台的使用规则。
