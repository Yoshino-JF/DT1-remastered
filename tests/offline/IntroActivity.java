package org.retrodroid.dt1;

import android.app.Activity;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.media.MediaPlayer;
import android.os.Bundle;
import android.view.*;
import android.widget.FrameLayout;

public final class IntroActivity extends Activity implements SurfaceHolder.Callback {
    private MediaPlayer player;
    private FrameLayout root;
    private SurfaceView surface;
    private boolean done, resumed, ready, skipped;
    private final Runnable timeout = () -> next("timeout");

    public void onCreate(Bundle state) {
        super.onCreate(state);
        if (!isTaskRoot()) { finish(); return; }
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().setFlags(1024,1024);
        root = new FrameLayout(this);
        root.setBackgroundColor(0xff000000);
        root.setSystemUiVisibility(5894);
        surface = new SurfaceView(this);
        surface.getHolder().addCallback(this);
        root.addView(surface);
        root.setOnClickListener(v -> next("skip"));
        setContentView(root);
        root.postDelayed(timeout,8000);
    }
    public void surfaceCreated(SurfaceHolder holder) {
        if(done || skipped) return;
        try(AssetFileDescriptor fd=getAssets().openFd("janfors.mp4")) {
            MediaPlayer p=player=new MediaPlayer();
            p.setDisplay(holder);
            p.setDataSource(fd.getFileDescriptor(),fd.getStartOffset(),fd.getLength());
            p.setOnErrorListener((mp,w,e)->{if(player==mp) next("codec");return true;});
            p.setOnCompletionListener(mp->{if(player==mp) next("complete");});
            p.setOnPreparedListener(mp->{
                if(mp!=player) return;
                int w=mp.getVideoWidth(), h=mp.getVideoHeight();
                if(w>0 && h>0) {
                    float f=Math.min((float)root.getWidth()/w,(float)root.getHeight()/h);
                    surface.setLayoutParams(new FrameLayout.LayoutParams(Math.round(w*f),Math.round(h*f),Gravity.CENTER));
                }
                ready=true;
                if(resumed) play();
            });
            p.prepareAsync();
        } catch(Exception e) { next("unavailable"); }
    }
    private void play() {
        try { player.start(); } catch(IllegalStateException e) { next("playback"); }
    }
    public void surfaceChanged(SurfaceHolder holder,int fmt,int w,int h) {}
    public void surfaceDestroyed(SurfaceHolder holder) { release(); }
    private void release() {
        ready=false;
        if(player!=null) {player.release(); player=null;}
    }
    protected void onResume() {
        super.onResume();
        resumed=true;
        if(root==null) return;
        if(skipped) next("resume");
        else if(ready) play();
    }
    protected void onPause() {
        resumed=false;
        skipped=true;
        release();
        super.onPause();
    }
    protected void onDestroy() {
        done=true;
        if(root!=null) root.removeCallbacks(timeout);
        release();
        super.onDestroy();
    }
    private void next(String reason) {
        if(done || isFinishing()) return;
        skipped=true;
        release();
        if(!resumed) return;
        done=true;
        root.removeCallbacks(timeout);
        android.util.Log.i("JanforsIntro",reason);
        Intent i=new Intent().setClassName(this,"com.madfingergames.unityplayer.MFUnityPlayerActivity");
        i.putExtra("unity","-force-gles30");
        startActivity(i);
        finish();
    }
}
