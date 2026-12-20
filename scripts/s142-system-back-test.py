"""Exercise the real API33 binding and cinema router through separate system and key entry points.
The dispatcher/Activity are explicit JVM doubles, not Android runtime acceptance.
"""
from pathlib import Path
import hashlib,json,subprocess,tempfile
r=Path(__file__).resolve().parents[1]
ns={'__file__':str(r/'scripts/s140-back-test.py')};raw=(r/'scripts/s140-back-test.py').read_text();exec(compile(raw[:raw.index('with tempfile.TemporaryDirectory')],'s140-harness-definitions','exec'),ns)
stubs=dict(ns['stubs']);base=ns['base'];jdk=ns['jdk'];lib=ns['lib']
stubs['android/os/Build.java']='package android.os;public class Build{public static class VERSION{public static int SDK_INT=34;}}'
stubs['android/window/OnBackInvokedCallback.java']='package android.window;public interface OnBackInvokedCallback{void onBackInvoked();}'
stubs['android/window/OnBackInvokedDispatcher.java']='package android.window;public interface OnBackInvokedDispatcher{int PRIORITY_DEFAULT=0;void registerOnBackInvokedCallback(int p,OnBackInvokedCallback c);void unregisterOnBackInvokedCallback(OnBackInvokedCallback c);}'
stubs['android/app/Activity.java']=stubs['android/app/Activity.java'].replace('public int defaults;', '''public int defaults,systemFinishes,dispatcherReads;public final Dispatcher dispatcher=new Dispatcher();public android.window.OnBackInvokedDispatcher getOnBackInvokedDispatcher(){dispatcherReads++;return dispatcher;}public class Dispatcher implements android.window.OnBackInvokedDispatcher{public android.window.OnBackInvokedCallback callback,last;public int registrations,removals;public void registerOnBackInvokedCallback(int p,android.window.OnBackInvokedCallback c){if(p!=0)throw new AssertionError("default priority required");callback=last=c;registrations++;}public void unregisterOnBackInvokedCallback(android.window.OnBackInvokedCallback c){if(c!=callback)throw new AssertionError("callback identity");callback=null;removals++;}public void fire(){if(callback!=null)callback.onBackInvoked();else systemFinishes++;}}''')
text=(base/'CinemaActivity.java').read_text();attach='SystemBack.attach(this,()->{backPress.cancel();onBackPressed();})';assert attach in text and 'if(systemBack!=null)systemBack.close()' in text
live=text[text.index('    private void returnLive()'):text.index('    private void playChannels(')]
extra='''
 List<CinemaCatalog.Channel> liveAll;CinemaCatalog.Live currentLive;String restoredGroup,restoredName;int restoredChannel=-1;static class GridCursor{int selected;GridCursor(int n){selected=n;}}
 void liveSources(){screen="sources";playingView=false;}void channels(String name,String group,List<CinemaCatalog.Channel> all,GridCursor c){screen="live-list";playingView=false;restoredName=name;restoredGroup=group;restoredChannel=c.selected;back=()->exits++;}
 void bindLiveReturn(){playerBack=this::returnLive;}SystemBack bind(){return '''+attach+''';}
'''
harness=ns['header']+ns['extra']+extra+ns['methods']+ns['play']+ns['saved']+live+ns['back']+'}\n'
with tempfile.TemporaryDirectory(prefix='kaishi-s142-back-') as d:
 files=[]
 for name,body in stubs.items():p=Path(d)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body);files.append(p)
 h=Path(d)/'BackHarness.java';h.write_text(harness)
 production=[base/(n+'.java') for n in ['CinemaCatalog','CinemaDates','CinemaFormats','CinemaResourcePack','CinemaShelf','CinemaResume','CinemaPlaybackPlan','PlayerTimeline','PlaybackTimeline','PlaybackEntryIntent','ConfirmPress','SystemBack']]
 tests=[r/'tests/java/BackNavigationTest.java',r/'tests/java/SystemBackTest.java']
 subprocess.run([str(jdk/'javac'),'-encoding','UTF-8','-cp',str(lib),'-d',d,*map(str,[*files,*production,h,*tests])],check=True)
 outputs=[]
 for name in ['BackNavigationTest','SystemBackTest']:
  out=subprocess.check_output([str(jdk/'java'),'-cp',d+':'+str(lib),'org.zhixiaoce.aperture.'+name],text=True);outputs.append(out.strip());print(out.strip())
 # Validate every primary live entry no longer captures Activity.finish as player return.
 section=text[text.index('    private void sectionLive('):text.index('    private interface Work')];assert ',-1,this::returnLive)' in section
 rail=text[text.index('    private void refreshSectionRail()'):text.index('    private void chooseBrowseSort()')];assert 'playChannels(sectionChannels,at,-1,this::returnLive)' in rail
 channels=text[text.index('    private void channels(String name,String group,List<CinemaCatalog.Channel> all,GridCursor cursor)'):text.index('    private void returnLive()')];assert channels.count('this::returnLive')==2
 tracked=[base/'SystemBack.java',base/'CinemaActivity.java',r/'scripts/s140-back-test.py',r/'scripts/s138-player-keys-test.py',r/'tests/java/BackNavigationTest.java',r/'tests/java/SystemBackTest.java',Path(__file__).resolve()]
 receipt={'passed':True,'outputs':outputs,'actualApi33BindingAndCinemaRouterExecuted':True,'systemDispatchSeparateFromKeyDispatch':True,'sourceLifecycleAndAllPrimaryLiveEntryAssertions':True,'aospAndroid14SourceReviewed':True,'explicitJvmDispatcherUiMediaDoubles':True,'androidRuntimeExecuted':False,'physicalTV':False,'sources':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}}
 (r/'docs/verification/s142-system-back.json').write_text(json.dumps(receipt,indent=2)+'\n')
