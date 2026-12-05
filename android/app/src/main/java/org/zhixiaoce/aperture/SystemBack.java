package org.zhixiaoce.aperture;

import android.app.Activity;
import android.os.Build;

/** Android 13+ can deliver Back without a KeyEvent or an onBackPressed call. */
final class SystemBack implements AutoCloseable {
    private boolean closed;
    private Runnable unregister;
    static SystemBack attach(Activity activity,Runnable action){
        SystemBack binding=new SystemBack();
        if(Build.VERSION.SDK_INT>=33)binding.unregister=Api33.attach(activity,()->{
            if(!binding.closed){android.util.Log.i("KaishiBack","entry=system");action.run();}
        });
        return binding;
    }
    @Override public void close(){
        if(closed)return;closed=true;
        if(unregister!=null){unregister.run();unregister=null;}
    }
    // Keep API33 types out of the outer class so Android 8-12 can load it.
    private static final class Api33 {
        static Runnable attach(Activity activity,Runnable action){
            android.window.OnBackInvokedDispatcher dispatcher=activity.getOnBackInvokedDispatcher();
            android.window.OnBackInvokedCallback callback=action::run;
            dispatcher.registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,callback);
            return ()->dispatcher.unregisterOnBackInvokedCallback(callback);
        }
    }
}
