# 下载与版本

**仅适配小米电视，Android 8+。** 当前标准版与爸妈版为 **V53 / 0.2.0-alpha.50**（爸妈版带-parents后缀），预发布测试版。修正播放器释放时主线程强制关闭HTTPS连接池的崩溃；保留原详情、片单和直播分组返回；保留原有播放交互、资源容量与照片修复。小米真机待复测。

[标准版 APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/kaishi-v53-standard-arm.apk) · [发行页面](https://github.com/xiaoerdata/aperture-tv-open/releases/tag/v0.2.0-alpha.50) · [校验和](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/SHA256SUMS) · [测试清单](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/testing-manifest.json)

[爸妈版 v53 APK](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/kaishi-v53-parents-arm.apk) · [爸妈版校验和](https://github.com/xiaoerdata/aperture-tv-open/releases/download/v0.2.0-alpha.50/SHA256SUMS-parents) · [爸妈版说明](RELEASE-V53.md)

## 从v18—v52升级

v53 沿用 v18—v52 的标准版包名与发行证书，可在原标准版上更新，不需卸载或重新配对。安装前保留数据；本版安装包大小以测试清单为准，默认支持 ARM32/64，不需要选择CPU架构。

## 与v17并存

旧临时签名私钥已丢失，无法对v17进行同签名覆盖升级。v18起按维护者选择使用新包名与v17并存安装，**不要卸载v17**。旧APK、标签和旧数据保留；新版不能自动读取旧版私有设置或NAS密码。

| 版本 | v18新包名 | v17保留包名 |
| --- | --- | --- |
| 标准版 | `org.zhixiaoce.kaishi` | `org.zhixiaoce.aperture` |
| 爸妈版 | `org.zhixiaoce.kaishi.parents` | `org.zhixiaoce.aperture.parents` |

从v17首次安装新版时，从原系统应用列表打开，重新配对家庭服务、添加NAS与影视来源。从v18更新保留其已有配置。需要时可以继续打开旧版。新旧四个开视包均排除原桌面候选；不自动切换默认桌面，不自动搬运凭证。详见[并存安装与迁移](MIGRATION-V18.md)。

[保留的v17发行](https://github.com/xiaoerdata/aperture-tv-open/releases/tag/v0.2.0-alpha.14)可继续下载。本版签名证书SHA-256以本次测试清单为准，今后升级须保持新版包名和证书、递增versionCode。安装提示签名冲突时先核对来源，不自动卸载。

## 安装与校验

完整下载所需附件后，可用 `sha256sum -c SHA256SUMS`（Linux）或 `shasum -a 256 -c SHA256SUMS`（macOS）核对。只下载一个APK时，对照该文件对应行。Windows使用 `Get-FileHash .\kaishi-v53-standard-arm.apk -Algorithm SHA256`。摘要相同只证明文件一致，不等于完成真机验收。

安装路径见[小米安装说明](../INSTALL.md)。默认作为普通应用，保留原桌面、小爱和小米账号。本机应用、内嵌影院、手输NAS不依赖电脑家庭服务；日程、统一片库和WorkBuddy另需运行家庭服务；本机相册上传和扫码留言不需要电脑服务；旧家庭服务相册仍关闭，新增独立[本机相册](LOCAL-GALLERY.md)。家庭服务默认HTTPS；选择私网IP的HTTP时，须在电视明确开启，CLI另加 `--allow-lan-http`。NAS凭证交接与Agent安装卸载仍要求可信HTTPS。

## 本次改动与测试范围

已安装 v52 或更早标准版时，用 v53 同签名覆盖更新；versionCode 为 53，不需卸载或清数据。

本版改动与真实验收边界见 [v53 发行说明](RELEASE-V53.md)。APK 与公开来源一致性见本版测试清单。标准版与爸妈版分别使用原包名和签名，可覆盖对应版本保留配置。

浏览器在 appassets 地址复现旧版初始化中断；单独更换屏保脚本后通过。Android28 / WebView66 隔离验证页面缩放与确认动作，省略大图和字体并绕过产品>=89内核门槛，不代表小米真机或完整应用验收。默认桌面、开机和 HOME 分发必须由小米固件提供支持。

屏保、天气与网络条件见[屏保与天气](AMBIENT-WEATHER-S71.md)。[保留的v29](https://github.com/xiaoerdata/aperture-tv-open/releases/tag/v0.2.0-alpha.26)可继续下载。


**资源容量：** V47取消影视站点、直播来源、多仓入口、资源总项数、频道与直接片单节目/集数的导入总数限制；原文件与展开后的配置分别最多4 MiB。远程目录分页、单页1000条/响应4 MiB、节目单及插件执行预算继续保护运行；部分TVBox插件结果仍最多512 KiB。详见[容量规则](RESOURCE-CAPACITY-S121.md)。
