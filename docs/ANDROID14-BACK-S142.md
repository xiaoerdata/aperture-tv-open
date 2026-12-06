# Android 14系统返回 · S142

后续更正（2026-12-06）：V52用户logcat明确走KeyEvent返回，崩溃发生在播放器主线程强制清空TLS连接池。系统回调遗漏与本次崩溃分开，原合成播放驱动没有覆盖真实release。处理见[播放器释放修复](PLAYER-RELEASE-S144.md)，本文其余部分保留当时记录。

V51真机反馈来自小米MiTV-MTSU0、Android14/API34，1080p输出、density320无覆盖；安装包SHA-256与V51公开标准包一致。用户报告点播播放约8秒且工具条隐藏时，一次BACK离开CinemaActivity，MainActivity显示“正在打开首页”。本机没有这组原始截图/Activity栈或可连接电视，只取得反馈文档；不能把用户报告写成本机实测。

## 已核实的遗漏

[AOSP Android14 Activity](https://android.googlesource.com/platform/frameworks/base/+/refs/tags/android-14.0.0_r1/core/java/android/app/Activity.java)的1727—1733行注册默认系统返回回调，目标是私有`onBackInvoked`；4086—4095行把返回交给ActivityTaskManager结束/退后台。该路径不会调用应用重写的`onBackPressed`。V51目标SDK35、未关闭系统返回模式，也未注册应用回调，只验证了KeyEvent和直接调用应用路由，遗漏了这个入口。

这与报告现象相符，但没有用户设备logcat，不能断言它是该机唯一原因。报告第二次返回弹出原桌面确认，不等于“重复同一个keyup被消费两次”；旧版键匹配检查不覆盖第一次系统返回绕过应用的情形。也不按报告中的临时命令承诺可以把code51直接覆盖降到code50，Android通常会拒绝低版本。

## 本次调整

- CinemaActivity注册API33+应用级`OnBackInvokedCallback`，以默认优先级调用同一返回路由，先取消待处理旧按键。销毁时解除注册，已关闭回调不能再次操作页面。API26—32不加载新的系统API，保留原遥控按键分派。
- 不禁用系统返回，不改首页兜底、HOME、小爱、density、分辨率或系统桌面。对话框继续由其独立窗口处理返回；影视内选集/线路/节目面板先关闭，主动工具条先退出，然后恢复V51已保留的详情和原片单。
- 直播首页和侧栏选频道原先把播放返回直接设为Activity.finish。本轮改回当前频道列表，沿用内存中的来源/分组和频道位置，无需重新取直播配置；播放中跨来源换组后返回也按当前实际播放来源恢复。

## 验证及边界

`python3 scripts/s142-system-back-test.py`执行真实SystemBack绑定、逐字提取的Cinema返回/详情/直播恢复方法。38项系统入口、API26/32/33/34/35、注销/过期回调、面板优先和直播分组位置检查通过；原23项返回检查独立通过。Dispatcher、Activity、UI及Media均为显式JVM协作者，不是Android运行时。默认系统退出的“旧版复现”也是按已核实AOSP行为建模，不能当作小米真机复现。

133份源码API编译与29项尺寸检查，以及既有22项Timeline、10项Cinema、8项NAS、34项直播侧栏/3项线路与10项来源返回分别记录。安装包构建和公开下载校验另见[V52](RELEASE-V52.md)。新夹具初次因重复字段及私有方法引用编译失败，修正夹具后通过；产品源码未因此放宽访问权限。

[系统返回检查](verification/s142-system-back.json) · [平台源码来源](verification/s142-platform-source.json) · [原生API](verification/s142-native-compile.json) · [设备驱动构建](verification/s142-device-driver.json)

## WorkBuddy复测

先覆盖安装V52，不卸载、不清数据、不改电视density。用现有合法测试来源走“片单→详情→播放”，等工具条隐藏后发一次`adb shell input keyevent 4`，确认顶层仍为CinemaActivity、画面是原详情；再次返回到原片单且焦点/筛选保留。分别测试电影、电视剧、综艺、收藏入口、切线后返回、工具条/选集/线路展开时的返回；直播跨分组和来源换频道后，返回应保留当前分组和频道。保留按键前后的`screencap`、`dumpsys activity activities`和本次时段logcat，私下核查`KaishiBack`、`AndroidRuntime`及ActivityTaskManager；不要公开私人影片、配对凭证或NAS信息。`KaishiBack entry=system`只证明进入系统绑定，不单独证明整条导航通过。

另有[Android测试驱动](../tests/android/systemback52/SystemBackRunner.java)，专门验证真实系统输入入口，使用合成播放状态，不启动解码、不连接媒体源、不修改已保存来源或照片。完成标准版release构建后运行`python3 scripts/s142-build-device-test.py`，再在专用测试设备安装生成的`artifacts/s142-return/device-test/test.apk`，执行：

```bash
adb shell am instrument -w org.zhixiaoce.kaishi.backtest/org.zhixiaoce.aperture.SystemBackRunner
```

驱动用系统shell发BACK并保存原生详情、片单、直播列表截图；生成目录在目标应用私有files内，结果会打印路径。它与真实来源连续播放验收分开，不能替代上述实片检查。当前无ADB设备、无Android模拟器，本轮只编译驱动，未运行，不提供合成的通过截图。测试完可卸载独立`org.zhixiaoce.kaishi.backtest`，不要卸载主应用。
