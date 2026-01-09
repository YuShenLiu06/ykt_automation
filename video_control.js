/**
 * 雨课堂视频控制脚本 - 通用版
 * 功能：播放视频、2倍速、屏蔽页面覆盖检测
 * 使用方法：在浏览器开发者工具控制台中粘贴并运行此脚本
 */

(function() {
    'use strict';
    
    // 配置参数
    const CONFIG = {
        targetSpeed: 2.0,           // 目标速度
        checkInterval: 100,          // 检查间隔（毫秒）
        enableDebug: false          // 是否启用调试模式
    };
    
    let video = null;
    let checkTimer = null;
    let originalSetPlaybackRate = null;
    let originalGetPlaybackRate = null;
    
    // 调试日志
    function debugLog(...args) {
        if (CONFIG.enableDebug) {
            console.log('[视频控制]', ...args);
        }
    }
    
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
            video.play();
            console.log('▶️ 视频已开始播放');
        } catch(e) {
            console.error('❌ 播放失败:', e);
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
    
    // 等待视频加载
    const initInterval = setInterval(function() {
        if (findVideo()) {
            clearInterval(initInterval);
            
            // 应用所有功能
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
        }
    }, 500);
    
    // 超时处理
    setTimeout(function() {
        if (!video) {
            console.error('❌ 未找到视频元素，请确保视频已加载');
            clearInterval(initInterval);
        }
    }, 10000);
    
    // 返回全局函数，方便调试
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
    
})();
