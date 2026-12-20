"""Real OkHttp/loopback sockets + production release, with explicit UI/media collaborators.
Socket.close guard models Android's network-on-main policy, not Android/Conscrypt execution.
"""
from pathlib import Path
import hashlib,json,subprocess,tempfile
r=Path(__file__).resolve().parents[1];base=r/'android/app/src/main/java/org/zhixiaoce/aperture';cache=r/'.android-local/gradle-user/caches/modules-2/files-2.1';jdk=r/'.android-local/jdk17/bin'
libs=[next((cache/p).rglob('*.jar')) for p in ['org.json/json/20160810','com.squareup.okhttp3/okhttp/4.12.0','com.squareup.okio/okio-jvm/3.6.0','org.jetbrains.kotlin/kotlin-stdlib/1.9.10']];cp=':'.join(map(str,libs))
ns={'__file__':str(r/'scripts/s140-back-test.py')};raw=(r/'scripts/s140-back-test.py').read_text();exec(compile(raw[:raw.index('with tempfile.TemporaryDirectory')],'back-double-definitions','exec'),ns)
text=(base/'CinemaPlayer.java').read_text();method=text[text.index('    void release()'):text.rfind('\n}')];before=(r/'tests/fixtures/release-v52/release.java.txt').read_text().rstrip()
player='''package org.zhixiaoce.aperture;import okhttp3.*;class ReleaseHarness{boolean released,playRequested=true;final CleanupHandler main=new CleanupHandler();ExoPlayer exo;Engine nativePlayer;OkHttpClient network;
 static class CleanupHandler{int clears;void removeCallbacksAndMessages(Object o){clears++;}}
 static class Engine{int releases;final ReleaseHarness owner;final Thread thread=Thread.currentThread();Engine(ReleaseHarness o){owner=o;}void release(){if(Thread.currentThread()!=thread||!owner.released)throw new AssertionError("engine must release on app thread after released flag");releases++;}}
 static class ExoPlayer extends Engine{ExoPlayer(ReleaseHarness o){super(o);}}
'''+method+'}\nclass BeforeReleaseHarness extends ReleaseHarness{'+before+'}\n'
# View composition stays a double, but now it executes the real player's release method.
extra=ns['extra'].replace('String screen="browse"','ReleaseHarness player;String screen="browse"').replace('generation++;playingView=false;screen="detail"','if(player!=null){player.release();player=null;}generation++;playingView=false;screen="detail"')
harness=ns['header']+extra+ns['methods']+ns['play']+ns['saved']+ns['back']+'}\n'
activity=(base/'CinemaActivity.java').read_text();screen=activity[activity.index('    private void screen('):activity.index('    private void grid(')];release=activity[activity.index('    private void release()'):activity.index('    private void invalidate()')];assert 'invalidate();release();playingView=false' in screen and 'player.release();player=null' in release
with tempfile.TemporaryDirectory(prefix='kaishi-s144-release-') as d:
 files=[]
 for name,body in ns['stubs'].items():p=Path(d)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body);files.append(p)
 stub=Path(d)/'android/os/NetworkOnMainThreadException.java';stub.write_text('package android.os;public class NetworkOnMainThreadException extends RuntimeException{}');files.append(stub)
 p=Path(d)/'ReleaseHarness.java';p.write_text(player);files.append(p);p=Path(d)/'BackHarness.java';p.write_text(harness);files.append(p)
 production=[base/(n+'.java') for n in ['CinemaCatalog','CinemaDates','CinemaFormats','CinemaResourcePack','CinemaShelf','CinemaResume','CinemaPlaybackPlan','PlayerTimeline','PlaybackTimeline','PlaybackEntryIntent','ConfirmPress','CinemaStreamHttp']]
 tests=[r/'tests/java/BackNavigationTest.java',r/'tests/java/PlayerReleaseTest.java']
 subprocess.run([str(jdk/'javac'),'-encoding','UTF-8','-cp',cp,'-d',d,*map(str,[*files,*production,*tests])],check=True)
 q=subprocess.run([str(jdk/'java'),'-cp',d+':'+cp,'org.zhixiaoce.aperture.PlayerReleaseTest'],capture_output=True,text=True,timeout=30);assert q.returncode==0,q.stdout+q.stderr;print(q.stdout.strip())
 tracked=[base/'CinemaPlayer.java',base/'CinemaActivity.java',base/'CinemaStreamHttp.java',r/'tests/java/PlayerReleaseTest.java',r/'tests/fixtures/release-v52/release.java.txt',r/'scripts/s140-back-test.py',r/'scripts/s138-player-keys-test.py',Path(__file__).resolve()]
 receipt={'passed':True,'output':q.stdout.strip(),'productionPlayerReleaseExtractedVerbatim':True,'productionBackAndRestoreMethodsExtractedVerbatim':True,'realOkHttp412AndLocalKeepAliveSockets':True,'oldEvictAllReproducesGuardedMainThreadCloseFailure':True,'idlePoolExpiresOnOkHttpWorker':True,'socketCloseMainThreadGuardIsExplicitJvmDouble':True,'mediaEnginesAndViewCompositionAreDoubles':True,'androidStrictModeExecuted':False,'conscryptExecuted':False,'realXiaomi':False,'sources':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}}
 (r/'docs/verification/s144-player-release.json').write_text(json.dumps(receipt,indent=2)+'\n')
