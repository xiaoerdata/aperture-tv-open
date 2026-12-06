# 播放返回的播放器释放崩溃 · S144

P154的V52反馈给出了logcat摘录：MiTV-MTSU0/API34、标准版code52安装包摘要与发行一致，播放后一次BACK触发主线程`NetworkOnMainThreadException`。调用链为`dispatchKeyEvent → backKey → onBackPressed → restoreDetails → cachedDetails → detailPanel → screen → CinemaActivity.release → CinemaPlayer.release → ConnectionPool.evictAll → ConscryptEngineSocket.close`，随后系统Force finishing影视Activity。未播放时返回不崩溃，是报告中的对照证据。

这次有明确的播放器清理崩溃证据。上一轮补系统返回入口未解决这个崩溃；该摘录实际走KeyEvent，没有证明系统回调被触发。V51/V52的本地导航替身与合成播放驱动没有执行真实播放器释放，因此漏掉了这一处。原始完整logcat文件和截图并未随本次粘贴附件到达本机，本记录不宣称自行复现了用户电视。

## 修正

`CinemaPlayer.release()`移除主线程的`network.connectionPool().evictAll()`，释放媒体引擎后将本实例`network`引用置空。OkHttp原有的有界空闲池和keep-alive回收继续在其工作线程上执行；不新增清理线程，不改缓存大小或网络策略。

播放器仍在应用线程正常释放，阻止后续播放回调，移除计时回调并释放ExoPlayer/原生MediaPlayer，保留重复release幂等性。离开播放后应释放媒体资源，不能为了展示缓存详情保留播放器、解码器和音频。Media3也要求在应用线程调用其控制方法，因此没有把整个release挪到后台或添加“主线程禁止release”断言。没有放宽StrictMode、吞掉网络异常或改动原有返回路由。

## 本地验证

```bash
python3 scripts/s144-player-release-test.py
python3 scripts/s129-stream-test.py
python3 scripts/s142-system-back-test.py
```

18项新检查逐字提取生产release方法，使用真实OkHttp4.12、生产流媒体HTTP策略和本机keep-alive连接。Socket.close处显式禁止测试UI线程关闭连接：V52原方法通过真实ConnectionPool.evictAll触发该异常，新方法不触发；空闲连接在OkHttp工作线程到期关闭。检查媒体引擎在应用线程释放、引用清理、重复释放、未准备/无网络、原生回退，并让原返回链的视图协作者实际执行此release后恢复详情、续播和原片单。

该Socket关闭守卫是JVM协作者，真实网络是本机HTTP，不是Android StrictMode、Conscrypt TLS或实体解码。首次夹具最后一项失败：旧evictAll在Socket.close抛异常前已从池移除连接，夹具只再次evictAll不能清理它。改为在测试工作线程显式清理夹具保存的旧Socket，并等待异步关闭完成；没有因此修改产品代码。它也说明只catch旧异常不能替代移除错误清池。

44项流媒体HTTP/range/策略检查、23项原返回及38项独立系统入口/直播恢复检查通过；133份原生API与29项尺寸检查分别记录。两版实际构建和发布摘要见[V53](RELEASE-V53.md)。

[真实OkHttp释放检查](verification/s144-player-release.json) · [原生API编译](verification/s144-native-compile.json) · [流媒体回归](verification/s129-stream.json) · [系统入口](verification/s142-system-back.json) · [Android驱动构建](verification/s144-device-driver.json)

## Android释放驱动与真机复测

新增[PlayerReleaseRunner](../tests/android/playerrelease53/PlayerReleaseRunner.java)：真实CinemaPlayer/Media3或原生引擎、真实Android本地TLS空闲连接，在主线程开启detectNetwork和penaltyDeathOnNetwork后连续两次release，验证不触发网络IO及池未被同步清空。TLS服务仅监听127.0.0.1、证书逐一固定，不连接真实影视源；不启动视频解码。测试临时TLS身份由构建脚本生成，只存在于单独私有测试APK，绝不进入产品APK、源码或六个发行附件，30天后需重新生成。

先定向构建标准版release，再运行`python3 scripts/s144-build-device-test.py`，将生成的`artifacts/s144-release-crash/device-test/test.apk`安装到专用测试机，执行：

```bash
adb shell am instrument -w org.zhixiaoce.kaishi.releasetest/org.zhixiaoce.aperture.PlayerReleaseRunner
```

结果保存在目标应用files目录并打印位置。测试驱动仅本地编译、签名，当前ADB无设备，未运行，也没有生成冒充真机的截图。测试结束可卸载独立`org.zhixiaoce.kaishi.releasetest`，不要卸载主应用。

用户实际验收仍需覆盖安装V53，保持原分辨率和density，以原合法来源分别测试电影/电视剧/综艺：播放画面持续至少15秒且工具条消失后一次BACK停在详情，第二次回原片单，线路、集数、进度、焦点和筛选保留。再测换线路、原生解码回退和直播退出；同步核查本次时段logcat没有NetworkOnMainThreadException/FATAL EXCEPTION/Force finishing，顶层Activity按阶段仍为CinemaActivity。Android8/9同流程另测，不将API编译当成老电视验收。截图、完整logcat及私人资源不自动公开。
