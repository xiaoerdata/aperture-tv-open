# V52 · Android 14播放返回

标准版`0.2.0-alpha.49`、爸妈版`0.2.0-alpha.49-parents`，versionCode52。预发布测试版，仅声明适配小米电视Android8+。

补齐Android13+系统返回入口：系统回调与遥控KeyEvent均进入影视自己的返回路由。先关闭面板或主动工具条，再回影片详情、原片单，保留V51的详情缓存与选集/线路恢复。直播播放返回改为当前分组和频道列表，跨来源换台后也恢复当前来源。

保留默认左右快退快进、原生首页照片屏与NAS/资源配置。不改系统分辨率、density、HOME或小爱。对应版本可直接覆盖安装，**不要卸载或清数据**。两版仍使用各自原包名和发行签名，ARM32/64通用。

- [标准版APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.49/kaishi-v52-standard-arm.apk) · [校验](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.49/SHA256SUMS)
- [爸妈版APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.49/kaishi-v52-parents-arm.apk) · [校验](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.49/SHA256SUMS-parents)

[原因、验证与WorkBuddy复测](ANDROID14-BACK-S142.md) · [开发记录](PUBLICATION-PRIVACY.md) · [过程底稿](PUBLICATION-PRIVACY.md)

本轮核实AOSP分发遗漏、执行本地双入口逻辑检查、编译Android设备驱动。没有连接用户电视，**尚未完成该机Android14返回及真实来源播放验收**；不能用本地替身通过代替真机结论。发行签名、构建和完整下载结果以发行页与测试清单为准。
