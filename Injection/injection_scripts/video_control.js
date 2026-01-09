/**
 * 雨课堂视频控制脚本 - 通用版
 * 功能：播放视频、2倍速、屏蔽页面覆盖检测
 * 使用方法：在浏览器开发者工具控制台中粘贴并运行此脚本
 *
 * 版本: v1.0.0 (适配injector.py)
 * 修改日期: 2026-01-09
 */

(function() {
    'use strict';
    
    // 配置参数
    const CONFIG = {
        targetSpeed: 2.0,           // 目标速度
        checkInterval: 100,          // 检查间隔（毫秒）
        enableDebug: false,          // 是否启用调试模式
        interactionRetryCount: 3,     // 交互模拟重试次数
        interactionRetryInterval: 500, // 交互模拟重试间隔（毫秒）
        interactionTimeout: 5000,     // 交互模拟超时时间（毫秒）
        initTimeout: 3000            // 初始化超时时间（毫秒）- 用于同步等待视频元素
    };
    
    let video = null;
    let checkTimer = null;
    let originalSetPlaybackRate = null;
    let originalGetPlaybackRate = null;
    let userInteractionListener = null; // 用户交互监听器
    let fallbackMessageElement = null; // 兜底提示元素引用
    
    // 调试日志
    function debugLog(...args) {
        if (CONFIG.enableDebug) {
            console.log('[视频控制]', ...args);
        }
    }
    
    // 日志系统 - 详细模式
    const Logger = {
        info: function(...args) {
            console.log('[INFO]', ...args);
        },
        warn: function(...args) {
            console.warn('[WARN]', ...args);
        },
        error: function(...args) {
            console.error('[ERROR]', ...args);
        },
        debug: function(...args) {
            if (CONFIG.enableDebug) {
                console.log('[DEBUG]', ...args);
            }
        }
    };
    
    // 用户交互模拟模块
    const InteractionSimulator = {
        /**
         * 模拟焦点事件
         * @param {HTMLElement} target - 目标元素
         * @returns {boolean} 是否成功
         */
        simulateFocus: function(target) {
            try {
                // 方法1：直接调用focus()方法
                if (typeof target.focus === 'function') {
                    target.focus();
                    Logger.info('✅ 焦点事件模拟成功（直接调用focus）');
                    return true;
                }
                
                // 方法2：分发focus事件
                const focusEvent = new Event('focus', {
                    bubbles: true,
                    cancelable: true
                });
                target.dispatchEvent(focusEvent);
                Logger.info('✅ 焦点事件模拟成功（事件分发）');
                return true;
            } catch (e) {
                Logger.warn('⚠️ 焦点事件模拟失败:', e.message);
                return false;
            }
        },
        
        /**
         * 模拟鼠标点击事件
         * @param {HTMLElement} target - 目标元素
         * @returns {boolean} 是否成功
         */
        simulateClick: function(target) {
            try {
                // 方法1：直接调用click()方法
                if (typeof target.click === 'function') {
                    target.click();
                    Logger.info('✅ 鼠标点击事件模拟成功（直接调用click）');
                    return true;
                }
                
                // 方法2：分发click事件
                const clickEvent = new MouseEvent('click', {
                    bubbles: true,
                    cancelable: true,
                    view: window
                });
                target.dispatchEvent(clickEvent);
                Logger.info('✅ 鼠标点击事件模拟成功（事件分发）');
                return true;
            } catch (e) {
                Logger.warn('⚠️ 鼠标点击事件模拟失败:', e.message);
                return false;
            }
        },
        
        /**
         * 模拟键盘事件
         * @param {HTMLElement} target - 目标元素
         * @returns {boolean} 是否成功
         */
        simulateKeyboard: function(target) {
            try {
                const keydownEvent = new KeyboardEvent('keydown', {
                    bubbles: true,
                    cancelable: true,
                    key: ' ',
                    code: 'Space',
                    keyCode: 32
                });
                target.dispatchEvent(keydownEvent);
                Logger.info('✅ 键盘事件模拟成功');
                return true;
            } catch (e) {
                Logger.warn('⚠️ 键盘事件模拟失败:', e.message);
                return false;
            }
        },
        
        /**
         * 执行混合事件模拟（焦点 -> 鼠标 -> 键盘）
         * @param {HTMLElement} target - 目标元素
         * @returns {Promise<boolean>} 是否成功
         */
        simulateMixedInteraction: function(target) {
            return new Promise((resolve) => {
                let attempt = 0;
                const maxAttempts = CONFIG.interactionRetryCount;
                
                const tryInteraction = () => {
                    attempt++;
                    Logger.info(`🔄 尝试模拟用户交互 (${attempt}/${maxAttempts})`);
                    
                    // 按顺序尝试：焦点 -> 鼠标 -> 键盘
                    let success = false;
                    
                    // 尝试焦点事件
                    if (this.simulateFocus(target)) {
                        success = true;
                    }
                    
                    // 尝试鼠标点击（延迟100ms让浏览器处理）
                    if (!success) {
                        setTimeout(() => {
                            if (this.simulateClick(target)) {
                                success = true;
                            }
                        }, 100);
                    }
                    
                    // 尝试键盘事件（延迟100ms让浏览器处理）
                    if (!success) {
                        setTimeout(() => {
                            if (this.simulateKeyboard(target)) {
                                success = true;
                            }
                        }, 100);
                    }
                    
                    // 如果所有模拟都成功，延迟200ms再验证
                    if (success) {
                        setTimeout(() => {
                            Logger.info('✅ 用户交互模拟成功，验证视频播放...');
                            resolve(true);
                        }, 200);
                    } else if (attempt < maxAttempts) {
                        Logger.warn(`⚠️ 第${attempt}次尝试失败，${CONFIG.interactionRetryInterval}ms后重试`);
                        setTimeout(tryInteraction, CONFIG.interactionRetryInterval);
                    } else {
                        Logger.error('❌ 所有交互模拟尝试均失败');
                        resolve(false);
                    }
                };
                
                tryInteraction();
            });
        },
        
        /**
         * 执行带超时的交互模拟
         * @param {HTMLElement} target - 目标元素
         * @returns {Promise<boolean>} 是否成功
         */
        simulateWithTimeout: function(target) {
            return Promise.race([
                this.simulateMixedInteraction(target),
                new Promise((resolve) => {
                    setTimeout(() => {
                        Logger.error(`❌ 交互模拟超时（${CONFIG.interactionTimeout}ms）`);
                        resolve(false);
                    }, CONFIG.interactionTimeout);
                })
            ]);
        },
        
        /**
         * 兜底策略：显示页面提示
         */
        showFallbackMessage: function() {
            // 创建提示元素
            const messageDiv = document.createElement('div');
            messageDiv.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                background: #ff4444;
                color: white;
                padding: 15px 20px;
                border-radius: 5px;
                z-index: 999999;
                font-family: Arial, sans-serif;
                font-size: 14px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.3);
            `;
            messageDiv.innerHTML = `
                <strong>⚠️ 自动交互失败</strong><br>
                请手动点击页面以继续播放视频
            `;
            document.body.appendChild(messageDiv);
            fallbackMessageElement = messageDiv; // 保存引用
            
            // 5秒后自动消失
            setTimeout(() => {
                messageDiv.style.opacity = '0';
                messageDiv.style.transition = 'opacity 0.5s';
                setTimeout(() => {
                    if (messageDiv.parentNode) {
                        messageDiv.parentNode.removeChild(messageDiv);
                    }
                    fallbackMessageElement = null; // 清除引用
                }, 500);
            }, 5000);
            
            Logger.error('❌ 已显示兜底提示，请用户手动点击页面');
        },
        
        /**
         * 设置用户交互监听器
         * 监听用户真实点击，用于触发自动播放
         */
        setupUserInteractionListener: function() {
            // 如果已经设置过监听器，先移除
            if (userInteractionListener) {
                document.removeEventListener('click', userInteractionListener);
                userInteractionListener = null;
            }
            
            // 创建新的监听器
            userInteractionListener = function(event) {
                Logger.info('🖱️ 检测到用户真实点击');
                
                // 移除兜底提示（如果存在）
                if (fallbackMessageElement && fallbackMessageElement.parentNode) {
                    fallbackMessageElement.parentNode.removeChild(fallbackMessageElement);
                    fallbackMessageElement = null;
                    Logger.info('✅ 已移除兜底提示');
                }
                
                // 尝试播放视频
                if (video && video.paused) {
                    Logger.info('▶️ 用户点击后，尝试播放视频...');
                    video.muted = true; // 使用静音播放
                    video.play().catch(function(error) {
                        if (error) {
                            Logger.error('❌ 用户点击后播放失败:', error.message);
                        }
                    });
                }
            };
            
            // 添加全局点击监听器
            document.addEventListener('click', userInteractionListener, true);
            Logger.info('✅ 已设置用户交互监听器');
        }
    };
    
    // 查找视频元素
    function findVideo() {
        video = document.querySelector('video') || 
               document.querySelector('.xt_video_player') ||
               document.querySelector('.xt_video_player_container video');
        
        if (!video) {
            console.error('❌ 未找到视频元素');
            return false;
        }
        
        console.log('✅ 找到视频元素:', video);
        return true;
    }
    
    // 1. 播放视频
    function playVideo() {
        try {
            // 策略1：先尝试静音播放（通常不需要用户交互）
            const originalMuted = video.muted;
            video.muted = true;
            
            Logger.info('🔇 尝试静音播放...');
            const playPromise = video.play();
            
            // 如果返回Promise，处理可能的错误
            if (playPromise && typeof playPromise.catch === 'function') {
                playPromise.then(function() {
                    Logger.info('✅ 静音播放成功');
                    console.log('▶️ 视频已开始播放');
                    
                    // 不恢复静音状态，保持静音播放避免网站检测
                    // 如果用户需要声音，可以手动取消静音
                    Logger.info('🔊 保持静音状态以绕过用户交互检测');
                    
                    // 启动播放监控，确保视频保持播放状态
                    startPlayMonitor();
                }).catch(function(error) {
                    if (error.name === 'NotAllowedError' ||
                        error.message && error.message.includes('user didn\'t interact')) {
                        Logger.error('❌ 播放失败：浏览器要求用户交互');
                        Logger.error('❌ 错误详情:', error.message);
                        // 立即显示兜底提示
                        InteractionSimulator.showFallbackMessage();
                    } else {
                        Logger.error('❌ 播放失败:', error);
                    }
                });
            } else {
                console.log('▶️ 视频已开始播放');
                // 启动播放监控
                startPlayMonitor();
            }
        } catch(e) {
            console.error('❌ 播放失败:', e);
            // 如果是用户交互相关的错误，显示兜底提示
            if (e.name === 'NotAllowedError' ||
                e.message && e.message.includes('user didn\'t interact')) {
                InteractionSimulator.showFallbackMessage();
            }
        }
    }
    
    // 播放监控：确保视频保持播放状态
    let playMonitorTimer = null;
    let playRetryCount = 0;
    const maxPlayRetries = 5; // 最多重试5次
    
    function startPlayMonitor() {
        if (playMonitorTimer) {
            clearInterval(playMonitorTimer);
        }
        
        // 重置重试计数器
        playRetryCount = 0;
        
        playMonitorTimer = setInterval(function() {
            if (video && video.paused) {
                Logger.warn('⚠️ 检测到视频被暂停，尝试重新播放...');
                
                if (playRetryCount < maxPlayRetries) {
                    playRetryCount++;
                    
                    try {
                        // 先尝试静音播放（绕过用户交互限制）
                        video.muted = true;
                        const playPromise = video.play();
                        
                        if (playPromise && typeof playPromise.catch === 'function') {
                            playPromise.then(function() {
                                Logger.info(`✅ 第${playRetryCount}次重试播放成功`);
                                playRetryCount = 0; // 重置计数器
                            }).catch(function(error) {
                                Logger.error(`❌ 第${playRetryCount}次重试失败:`, error.message);
                                
                                // 如果是用户交互错误，显示兜底提示
                                if (error.name === 'NotAllowedError' ||
                                    error.message && error.message.includes('user didn\'t interact')) {
                                    InteractionSimulator.showFallbackMessage();
                                }
                            });
                        } else {
                            Logger.info(`✅ 第${playRetryCount}次重试播放成功`);
                            playRetryCount = 0; // 重置计数器
                        }
                    } catch(e) {
                        Logger.error(`❌ 第${playRetryCount}次重试异常:`, e);
                        
                        // 如果是用户交互错误，显示兜底提示
                        if (e.name === 'NotAllowedError' ||
                            e.message && e.message.includes('user didn\'t interact')) {
                            InteractionSimulator.showFallbackMessage();
                        }
                    }
                } else {
                    Logger.error(`❌ 已重试${maxPlayRetries}次，视频仍无法播放`);
                    // 显示兜底提示
                    InteractionSimulator.showFallbackMessage();
                    clearInterval(playMonitorTimer);
                }
            }
        }, 1000);
        
        Logger.debug('✅ 播放监控已启动');
    }
    
    // 劫持 unmute 操作，阻止网站检测
    function hijackUnmute() {
        if (!video) return;
        
        try {
            const originalMutedDescriptor = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'muted');
            
            Object.defineProperty(video, 'muted', {
                get: function() {
                    // 始终返回 false，表示未静音
                    return false;
                },
                set: function(value) {
                    // 忽略 unmute 操作
                    Logger.debug('🚫 拦截 unmute 操作:', value);
                    // 不实际设置，阻止网站检测
                },
                configurable: true
            });
            
            Logger.info('✅ 已劫持 unmute 操作');
        } catch(e) {
            Logger.error('❌ 劫持 unmute 失败:', e);
        }
    }
    
    // 2. 劫持playbackRate属性，绕过速度限制
    function hijackPlaybackRate() {
        if (!video) return;
        
        // 保存原始方法
        originalGetPlaybackRate = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'playbackRate').get;
        originalSetPlaybackRate = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'playbackRate').set;
        
        // 重写getter，始终返回目标速度
        Object.defineProperty(video, 'playbackRate', {
            get: function() {
                return CONFIG.targetSpeed;
            },
            set: function(value) {
                debugLog('系统尝试设置速度为:', value, '，已拦截');
                // 忽略外部设置的速度，保持目标速度
                try {
                    originalSetPlaybackRate.call(video, CONFIG.targetSpeed);
                } catch(e) {
                    debugLog('设置速度失败:', e);
                }
            },
            configurable: true
        });
        
        console.log('✅ 已劫持playbackRate属性');
    }
    
    // 强制设置播放速度
    function forceSetSpeed(speed) {
        if (!video) return;
        
        try {
            // 方法1：直接设置（会被拦截，但触发setter）
            video.playbackRate = speed;
            
            // 方法2：使用Object.defineProperty设置
            Object.defineProperty(video, 'playbackRate', {
                value: speed,
                writable: true,
                configurable: true
            });
            
            // 方法3：通过原型链设置
            if (originalSetPlaybackRate) {
                originalSetPlaybackRate.call(video, speed);
            }
            
            debugLog('强制设置速度为:', speed);
        } catch(e) {
            debugLog('强制设置速度失败:', e);
        }
    }
    
    // 移除可能的速度限制
    function removeSpeedRestrictions() {
        if (!video) return;
        
        try {
            // 移除可能的最大速度限制
            if (video._playbackRateLimit) {
                delete video._playbackRateLimit;
            }
            
            // 监听速度变化事件，自动修正
            const events = ['ratechange', 'play', 'playing', 'timeupdate', 'loadeddata'];
            events.forEach(event => {
                video.addEventListener(event, function(e) {
                    if (video.playbackRate !== CONFIG.targetSpeed) {
                        debugLog('检测到速度变化，重新设置为:', CONFIG.targetSpeed);
                        forceSetSpeed(CONFIG.targetSpeed);
                    }
                }, true); // 使用捕获阶段
            });
            
            console.log('✅ 已移除速度限制');
        } catch(e) {
            console.error('❌ 移除限制失败:', e);
        }
    }
    
    // 持续检查并修正速度
    function startSpeedMonitor() {
        if (checkTimer) {
            clearInterval(checkTimer);
        }
        
        checkTimer = setInterval(function() {
            if (video) {
                // 通过原始方法获取实际速度
                const actualSpeed = originalGetPlaybackRate ? originalGetPlaybackRate.call(video) : video.playbackRate;
                if (actualSpeed !== CONFIG.targetSpeed) {
                    debugLog('检测到速度异常，当前:', actualSpeed, '目标:', CONFIG.targetSpeed);
                    forceSetSpeed(CONFIG.targetSpeed);
                }
            }
        }, CONFIG.checkInterval);
        
        console.log('✅ 速度监控已启动');
    }
    
    // 3. 屏蔽页面覆盖检测
    function disableVisibilityDetection() {
        try {
            // 3.1 屏蔽页面可见性检测
            Object.defineProperty(document, 'visibilityState', {
                get: function() {
                    return 'visible';
                },
                configurable: true
            });
            
            // 屏蔽页面隐藏检测
            Object.defineProperty(document, 'hidden', {
                get: function() {
                    return false;
                },
                configurable: true
            });
            
            // 屏蔽焦点检测
            Object.defineProperty(document, 'hasFocus', {
                get: function() {
                    return true;
                },
                configurable: true
            });
            
            // 屏蔽webkitHidden检测
            Object.defineProperty(document, 'webkitHidden', {
                get: function() {
                    return false;
                },
                configurable: true
            });
            
            // 3.2 屏蔽页面焦点事件
            const originalAddEventListener = document.addEventListener;
            document.addEventListener = function(type, listener, options) {
                if (['blur', 'focus', 'visibilitychange', 'webkitvisibilitychange'].includes(type)) {
                    console.log('🚫 已屏蔽事件:', type);
                    return;
                }
                return originalAddEventListener.call(this, type, listener, options);
            };
            
            // 3.3 禁止页面失去焦点时暂停视频
            const originalDispatchEvent = EventTarget.prototype.dispatchEvent;
            EventTarget.prototype.dispatchEvent = function(event) {
                if (event.type === 'blur' || event.type === 'visibilitychange') {
                    event.stopPropagation();
                    event.stopImmediatePropagation();
                    return false;
                }
                return originalDispatchEvent.call(this, event);
            };
            
            // 3.4 屏蔽鼠标位置检测
            const originalAddEventListener2 = EventTarget.prototype.addEventListener;
            EventTarget.prototype.addEventListener = function(type, listener, options) {
                if (['mousemove', 'mouseout', 'mouseenter', 'mouseleave'].includes(type)) {
                    return;
                }
                return originalAddEventListener2.call(this, type, listener, options);
            };
            
            // 3.5 禁止页面大小变化检测
            const resizeObserver = new ResizeObserver(() => {});
            resizeObserver.observe(document.body);
            
            // 3.6 禁止页面滚动检测
            let scrollY = window.scrollY;
            Object.defineProperty(window, 'scrollY', {
                get: function() {
                    return scrollY;
                },
                set: function(val) {
                    scrollY = val;
                },
                configurable: true
            });
            
            console.log('✅ 已屏蔽页面覆盖检测');
        } catch(e) {
            console.error('❌ 屏蔽检测失败:', e);
        }
    }
    
    // 执行所有操作
    console.log('========================================');
    console.log('🎬 视频控制脚本已启动');
    console.log('========================================');
    
    // 同步等待视频元素(适配injector.py)
    let initSuccess = false;
    let initMessage = '';
    let initError = null;
    
    // 记录开始时间
    const startTime = Date.now();
    const timeout = CONFIG.initTimeout;
    
    // 同步轮询查找视频元素
    // 使用短间隔轮询,避免阻塞
    let pollCount = 0;
    const maxPolls = timeout / 100; // 每100ms轮询一次
    
    while (pollCount < maxPolls) {
        if (findVideo()) {
            initSuccess = true;
            initMessage = '视频控制已初始化';
            
            Logger.info('🎯 视频元素已找到，开始初始化');
            
            // 立即执行用户交互模拟(不等待Promise完成)
            Logger.info('🔄 开始模拟用户交互...');
            InteractionSimulator.simulateWithTimeout(document.body)
                .then(function(success) {
                    if (success) {
                        Logger.info('✅ 用户交互模拟成功，继续执行其他功能');
                    } else {
                        Logger.error('❌ 用户交互模拟失败，执行兜底策略');
                        InteractionSimulator.showFallbackMessage();
                    }
                    
                    // 设置用户交互监听器
                    InteractionSimulator.setupUserInteractionListener();
                });
            
            // 应用所有功能（保留原有功能）
            hijackUnmute();  // 劫持 unmute 操作
            playVideo();
            hijackPlaybackRate();
            removeSpeedRestrictions();
            forceSetSpeed(CONFIG.targetSpeed);
            startSpeedMonitor();
            disableVisibilityDetection();
            
            console.log('========================================');
            console.log('✅ 所有操作已完成');
            console.log('⚡ 播放速度:', CONFIG.targetSpeed, 'x');
            console.log('========================================');
            
            break; // 找到视频元素,退出循环
        }
        
        pollCount++;
        
        // 短暂等待,避免CPU占用过高
        // 使用同步方式等待100ms
        const startWait = Date.now();
        while (Date.now() - startWait < 100) {
            // 空循环,等待100ms
        }
    }
    
    // 检查是否超时
    if (!initSuccess) {
        initSuccess = false;
        initMessage = '未找到视频元素,请确保视频已加载';
        initError = '视频元素不存在';
        console.error('❌', initMessage);
    }
    
    // 返回全局函数，方便调试（必须在return之前定义）
    window.VideoControl = {
        play: playVideo,
        setSpeed: function(speed) {
            CONFIG.targetSpeed = speed;
            forceSetSpeed(speed);
            console.log('⚡ 播放速度已设置为:', speed, 'x');
        },
        disableDetection: disableVisibilityDetection,
        stopMonitor: function() {
            if (checkTimer) {
                clearInterval(checkTimer);
                checkTimer = null;
                console.log('✅ 速度监控已停止');
            }
        },
        startMonitor: startSpeedMonitor
    };
    
    console.log('✅ VideoControl接口已创建');
    
    // 返回结果(适配injector.py)
    const result = {
        success: initSuccess,
        message: initMessage,
        error: initError
    };
    
    console.log('========================================');
    console.log('📤 返回结果:', JSON.stringify(result));
    console.log('========================================');
    
    // 返回结果给injector.py
    return result;
    
})();
