package org.zhixiaoce.aperture;
import android.app.*;import android.content.Intent;import android.os.*;import android.widget.TextView;import java.io.*;import java.lang.reflect.*;import java.util.*;import org.json.*;
/** Development-only: real Android system Back, synthetic playback state, no decoder or source acceptance. */
public final class SystemBackRunner extends Instrumentation {
 private CinemaActivity cinema;private File output;private int assertions;private final JSONArray images=new JSONArray();
 private Object get(String name)throws Exception{Field f=CinemaActivity.class.getDeclaredField(name);f.setAccessible(true);return f.get(cinema);}
 private void set(String name,Object value)throws Exception{Field f=CinemaActivity.class.getDeclaredField(name);f.setAccessible(true);f.set(cinema,value);}
 private Object call(String name,Class<?>[] types,Object...values)throws Exception{Method m=CinemaActivity.class.getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(cinema,values);}
 interface Work{void run()throws Exception;}
 private void ui(Work w){runOnMainSync(()->{try{w.run();}catch(Exception e){throw new RuntimeException(e);}});}
 private void check(boolean ok,String label){assertions++;if(!ok)throw new AssertionError(label);Bundle b=new Bundle();b.putString("check",label);sendStatus(0,b);}
 private void systemBack()throws Exception{try(ParcelFileDescriptor fd=getUiAutomation().executeShellCommand("input keyevent 4");InputStream in=new ParcelFileDescriptor.AutoCloseInputStream(fd)){byte[] b=new byte[512];while(in.read(b)!=-1){}}SystemClock.sleep(700);waitForIdleSync();}
 private void picture(String name)throws Exception{android.graphics.Bitmap b=getUiAutomation().takeScreenshot();if(b==null)throw new AssertionError("screenshot unavailable");try(OutputStream stream=new FileOutputStream(new File(output,name+".png"))){b.compress(android.graphics.Bitmap.CompressFormat.PNG,100,stream);}b.recycle();images.put(name+".png");}
 private void syntheticVideo(Runnable back)throws Exception{set("playingView",true);set("sectionFullscreen",true);set("playerBack",back);set("back",back);TextView text=new TextView(cinema);text.setText("合成播放状态 · 未启动解码");text.setTextColor(-1);text.setTextSize(38);text.setBackgroundColor(0xff101820);cinema.setContentView(text);}
 @Override public void onCreate(Bundle args){start();}
 @Override public void onStart(){JSONObject report=new JSONObject();Bundle result=new Bundle();boolean passed=false;try{
  if(Build.VERSION.SDK_INT<33)throw new IllegalStateException("此驱动专门检查API33+系统返回；旧版遥控路径另测");
  cinema=(CinemaActivity)startActivitySync(new Intent().setClassName(getTargetContext().getPackageName(),CinemaActivity.class.getName()).putExtra("view","settings").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
  output=new File(getTargetContext().getFilesDir(),"system-back-v52-"+System.currentTimeMillis());if(!output.mkdir())throw new IOException("new evidence directory required");
  final CinemaCatalog.Site site=new CinemaCatalog.Site("合成来源","https://example.invalid/api","system-back-test",1,Collections.emptyMap());
  final CinemaCatalog.Line line=new CinemaCatalog.Line("合成线路");line.episodes.add(new CinemaCatalog.Episode("合成第1集","https://example.invalid/test.mp4"));final List<CinemaCatalog.Line> lines=Arrays.asList(line);final CinemaCatalog.Item item=new CinemaCatalog.Item("system-back-test","合成影片","",lines);item.year="2026";
  final JSONObject ref=CinemaShelf.ref("vod",site.key,item.id,item.name,"");final CinemaResume.Selection selection=CinemaResume.select(lines,null);
  final Class<?> cursorClass=Class.forName("org.zhixiaoce.aperture.CinemaActivity$DetailCursor");Constructor<?> constructor=cursorClass.getDeclaredConstructor();constructor.setAccessible(true);final Object cursor=constructor.newInstance();
  final Runnable list=()->{try{call("renderBrowse",new Class[]{});}catch(Exception e){throw new RuntimeException(e);}};
  final Class<?>[] types={CinemaCatalog.Site.class,CinemaCatalog.Item.class,List.class,JSONObject.class,Runnable.class,CinemaResume.Selection.class,cursorClass};
  ui(()->{set("config",new CinemaCatalog.Config(false));set("sectionSite",site);set("sectionItems",new ArrayList<>(Arrays.asList(item)));set("sectionPage",7);set("sectionPages",9);set("browseName","合成片单");set("filterYear","2026");call("cachedDetails",types,site,item,lines,ref,list,selection,cursor);Runnable restore=()->{try{call("restoreDetails",types,site,item,lines,ref,list,selection,cursor);}catch(Exception e){throw new RuntimeException(e);}};syntheticVideo(restore);});
  picture("00-synthetic-playback");systemBack();ui(()->check(!cinema.isFinishing()&&!((Boolean)get("playingView"))&&item.id.equals(get("sectionItemId")),"system Back stays in native detail"));picture("01-detail");
  systemBack();ui(()->check(!cinema.isFinishing()&&get("browsePanel")!=null&&((Integer)get("sectionPage"))==7&&"2026".equals(get("filterYear")),"second system Back restores actual native catalogue and filters"));picture("02-catalogue");
  ui(()->{set("view","live");set("liveQueue",true);set("playingChannels",Arrays.asList(new CinemaCatalog.Channel("合成频道A","分组A",Arrays.asList("https://example.invalid/a")),new CinemaCatalog.Channel("合成频道B","分组B",Arrays.asList("https://example.invalid/b"))));set("playingIndex",1);syntheticVideo(()->{try{call("returnLive",new Class[]{});}catch(Exception e){throw new RuntimeException(e);}});});
  systemBack();ui(()->check(!cinema.isFinishing()&&!((Boolean)get("playingView"))&&"分组B".equals(get("sectionRailMode")),"live system Back restores current group and channel list"));picture("03-live-list");passed=true;
 }catch(Throwable error){try{report.put("error",android.util.Log.getStackTraceString(error));if(output!=null)picture("failure");}catch(Exception ignored){}}
 try{report.put("passed",passed).put("assertions",assertions).put("api",Build.VERSION.SDK_INT).put("systemShellKeyEvents",true).put("syntheticPlaybackState",true).put("decoderExecuted",false).put("realProviderPlaybackAccepted",false).put("images",images);if(output!=null)try(OutputStream stream=new FileOutputStream(new File(output,"report.json"))){stream.write(report.toString(2).getBytes("UTF-8"));}result.putString("report",report.toString());if(output!=null)result.putString("privateEvidencePath",output.toString());}catch(Exception e){result.putString("writeError",e.toString());}
 if(cinema!=null)runOnMainSync(cinema::finish);finish(passed?Activity.RESULT_OK:Activity.RESULT_CANCELED,result);
 }
}
