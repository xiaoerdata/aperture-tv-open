# V53 · 播放返回崩溃修复

标准版`0.2.0-alpha.50`、爸妈版`0.2.0-alpha.50-parents`，versionCode53。预发布测试版，仅声明适配小米电视Android8+。

修正V52反馈定位的崩溃：播放器释放时不再在主线程强制清空OkHttp连接池，避免关闭HTTPS连接时触发NetworkOnMainThreadException。媒体引擎正常释放，空闲连接按OkHttp自身机制后台到期回收。

保留影片详情/原片单返回、线路与进度记忆、直播分组恢复、左右快退快进及原生照片屏。不改系统HOME、小爱、分辨率或density。**对应版本直接覆盖安装，不卸载、不清数据**；两版保持各自原包名和发行签名，ARM32/64通用。

- [标准版APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/kaishi-v53-standard-arm.apk) · [校验](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/SHA256SUMS)
- [爸妈版APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/kaishi-v53-parents-arm.apk) · [校验](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/SHA256SUMS-parents)

[原因、验证和真机复测](PLAYER-RELEASE-S144.md) · [开发记录](PUBLICATION-PRIVACY.md) · [过程底稿](PUBLICATION-PRIVACY.md)

新增本地真实OkHttp连接释放回归和Android本地TLS测试驱动。JVM使用明确的线程守卫、UI及媒体协作者；Android驱动只编译，未运行。没有连接这台用户电视，实际来源播放返回及老电视仍待验收，不能把本地通过写成真机通过。构建、签名、完整下载结果以发行页和测试清单为准。
