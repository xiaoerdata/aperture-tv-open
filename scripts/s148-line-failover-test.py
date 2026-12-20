"""Exercise the production recovery methods with a deterministic playback scheduler."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / 'android/app/src/main/java/org/zhixiaoce/aperture'
jdk = root / '.android-local/jdk17/bin'
cache = root / '.android-local/gradle-user/caches/modules-2/files-2.1/org.json/json/20160810'
json_jar = next(cache.rglob('*.jar'))
activity = (base / 'CinemaActivity.java').read_text()
recovery = activity[activity.index('    private boolean canRecoverLine()'):activity.index('    private void episodes(')]
live = activity[activity.index('    private void playChannels('):activity.index('    private void sites()')]
position = activity[activity.index('    private void rememberVodPosition()'):activity.index('    private void replayVod(')]
assert 'session.state()==PlaybackSession.State.PREPARING){playerFailure();}},LINE_TIMEOUT_MS)' in activity
assert 'if(liveQueue&&canRecoverLine()){playerFailure();return;}' in activity
assert 'automatic&&(interruptions!=display.interruptions()||!display.active())' in activity
harness = '''package org.zhixiaoce.aperture;
import java.util.*;
import org.json.JSONObject;

class RecoveryHarness {
    static final long LINE_TIMEOUT_MS = 25000L;
    static class View { static final int VISIBLE=0; }
    static class Label {
        String text;
        void setText(String value){text=value;}
        void setVisibility(int value){}
    }
    static class CinemaPlayer {
        long position=42000;
        boolean released;
        long getCurrentPosition(){return position;}
        void release(){released=true;}
    }
    static class Scheduler {
        final List<Runnable> posts=new ArrayList<>();
        final Map<Runnable,Long> deadlines=new LinkedHashMap<>();
        long now;
        void post(Runnable action){posts.add(action);}
        void postDelayed(Runnable action,long delay){deadlines.put(action,now+delay);}
        void removeCallbacks(Runnable action){deadlines.remove(action);}
        void drain(){while(!posts.isEmpty())posts.remove(0).run();}
        void advance(long millis){
            now+=millis;
            for(Runnable action:new ArrayList<>(deadlines.keySet())){
                if(deadlines.get(action)>now)continue;
                deadlines.remove(action);
                action.run();
            }
            drain();
        }
    }
    final Scheduler main=new Scheduler();
    final DisplayLifecycle display=new DisplayLifecycle();
    final PlaybackSession session=new PlaybackSession(new PlaybackSession.Focus(){
        public boolean request(long token,Runnable lost){return true;}
        public void abandon(long token){}
    },new PlaybackSession.Output(){
        public void start(){}
        public void pause(){}
        public void changed(PlaybackSession.State state){updateBufferTimeout();}
    });
    final Runnable bufferTimeout=this::onBufferTimeout;
    final Runnable playerBack=()->{};
    final Label status=new Label(),playerStatus=new Label();
    final CinemaShelf shelf;
    final CinemaCatalog.Live currentLive=null;
    boolean destroyed,playingView=true,prepared=true,liveQueue,playerBuffering,bufferTimeoutArmed,hasPlayed=true;
    int generation=1,failedTurn=-1,playingIndex,livePlays,vodPlays;
    CinemaPlayer player=new CinemaPlayer();
    CinemaLineAttempts liveLineAttempts;
    CinemaPlaybackPlan vodPlan;
    List<CinemaCatalog.Channel> playingChannels;
    CinemaCatalog.Episode playing;
    String lineSwitchNotice,playingLine;
    Runnable origin;
    RecoveryHarness() throws Exception {
        shelf=new CinemaShelf("[]");
        display.bind(session::active);
        display.resumed(true);display.focused(true);
        session.begin();session.surface(true);session.prepared();
    }
    JSONObject liveRef(CinemaCatalog.Live source,CinemaCatalog.Channel channel) throws Exception {
        return CinemaShelf.ref("live","fixture",channel.name,channel.name,channel.group);
    }
    void play(List<CinemaCatalog.Episode> episodes,int at,boolean live,Runnable previous,List<JSONObject> refs,String line){
        playing=episodes.get(at);playingIndex=at;playingLine=line;origin=previous;livePlays++;
        liveQueue=live;generation++;playerBuffering=false;cancelBufferTimeout();
    }
    void attemptVod(boolean automatic){if(!automatic)throw new AssertionError("expected auto");vodPlays++;generation++;}
    void open(List<CinemaCatalog.Channel> channels,int index,int line){playChannels(channels,index,line,playerBack);}
    void fail(){playerFailure();}
    void buffering(boolean value){playerBuffering=value;updateBufferTimeout();}
'''+live+position+recovery+'}\n'

sources = [base / (name + '.java') for name in (
    'CinemaCatalog', 'CinemaDates', 'CinemaFormats', 'CinemaResourcePack', 'CinemaShelf',
    'CinemaResume', 'CinemaPlaybackPlan', 'PlaybackSession', 'DisplayLifecycle', 'CinemaLineAttempts',
)]
test = root / 'tests/java/LineFailoverTest.java'
with tempfile.TemporaryDirectory(prefix='kaishi-line-recovery-') as temp:
    work = Path(temp)
    stub = work / 'RecoveryHarness.java'
    stub.write_text(harness)
    subprocess.run([str(jdk/'javac'), '-encoding', 'UTF-8', '-cp', str(json_jar), '-d', temp,
                    *map(str, sources), str(stub), str(test)], check=True)
    result = subprocess.check_output([str(jdk/'java'), '-cp', f'{temp}:{json_jar}',
                                      'org.zhixiaoce.aperture.LineFailoverTest'], text=True, timeout=30).strip()
    print(result)
tracked = [base/'CinemaActivity.java', *sources, test, Path(__file__)]
receipt = {'passed': True, 'output': result, 'productionRecoveryAndLiveEntryExtracted': True,
           'schedulerAndMediaDoubles': True, 'actualDeviceTested': False,
           'sources': {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}}
(root/'docs/verification/s148-line-failover.json').write_text(json.dumps(receipt, indent=2)+'\n')
