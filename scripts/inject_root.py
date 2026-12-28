import os
import pathlib

root = pathlib.Path("android")
manifest_path = root / "app/src/main/AndroidManifest.xml"
java_dir = root / "app/src/main/java/com/alaladj/texapp"
java_dir.mkdir(parents=True, exist_ok=True)

# 1) تحديث AndroidManifest.xml
manifest = manifest_path.read_text(encoding="utf-8")

perms = [
    '<uses-permission android:name="android.permission.INTERNET" />',
    '<uses-permission android:name="android.permission.RECORD_AUDIO" />',
    '<uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />',
    '<uses-permission android:name="android.permission.FOREGROUND_SERVICE" />',
    '<uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />',
]
for p in perms:
    if p not in manifest:
        manifest = manifest.replace("<manifest ", "<manifest\n    ", 1)
        manifest = manifest.replace("<application", "\n    " + "\n    ".join(perms) + "\n\n    <application", 1)
        break

service_decl = """
        <service
            android:name=".OverlayService"
            android:enabled="true"
            android:exported="false"
            android:foregroundServiceType="specialUse" />
"""
if "OverlayService" not in manifest:
    manifest = manifest.replace("</application>", service_decl + "\n    </application>", 1)

manifest_path.write_text(manifest, encoding="utf-8")

# 2) إنشاء OverlayService.java
overlay_java = """package com.alaladj.texapp;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.IBinder;
import android.provider.Settings;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.TextView;

public class OverlayService extends Service {
    public static final String EXTRA_LABEL = "label";
    public static final String EXTRA_BUSY = "busy";
    private WindowManager wm;
    private TextView bubble;

    @Override
    public void onCreate() {
        super.onCreate();
        startForegroundCompat();
        if (!Settings.canDrawOverlays(this)) {
            stopSelf();
            return;
        }
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        bubble = new TextView(this);
        bubble.setText("⚡");
        bubble.setTextColor(Color.BLACK);
        bubble.setTextSize(20f);
        bubble.setGravity(Gravity.CENTER);
        bubble.setBackgroundColor(Color.parseColor("#00E5FF"));
        int size = (int) (56 * getResources().getDisplayMetrics().density);

        int type = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            : WindowManager.LayoutParams.TYPE_PHONE;

        WindowManager.LayoutParams params = new WindowManager.LayoutParams(
            size, size, type,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        );
        params.gravity = Gravity.TOP | Gravity.START;
        params.x = 40;
        params.y = 300;

        bubble.setOnTouchListener(new View.OnTouchListener() {
            private int initialX, initialY;
            private float initialTouchX, initialTouchY;
            private boolean moved;

            @Override
            public boolean onTouch(View v, MotionEvent event) {
                switch (event.getAction()) {
                    case MotionEvent.ACTION_DOWN:
                        initialX = params.x;
                        initialY = params.y;
                        initialTouchX = event.getRawX();
                        initialTouchY = event.getRawY();
                        moved = false;
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        int dx = (int) (event.getRawX() - initialTouchX);
                        int dy = (int) (event.getRawY() - initialTouchY);
                        if (Math.abs(dx) > 8 || Math.abs(dy) > 8) moved = true;
                        params.x = initialX + dx;
                        params.y = initialY + dy;
                        wm.updateViewLayout(bubble, params);
                        return true;
                    case MotionEvent.ACTION_UP:
                        if (!moved) {
                            Intent launch = new Intent(OverlayService.this, MainActivity.class);
                            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                            startActivity(launch);
                        }
                        return true;
                }
                return false;
            }
        });

        wm.addView(bubble, params);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (bubble != null && intent != null) {
            boolean busy = intent.getBooleanExtra(EXTRA_BUSY, false);
            bubble.setText(busy ? "⏳" : "⚡");
        }
        return START_STICKY;
    }

    private void startForegroundCompat() {
        String channelId = "ala_ladj_overlay";
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel ch = new NotificationChannel(
                channelId, "ala ladj Overlay", NotificationManager.IMPORTANCE_LOW
            );
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) nm.createNotificationChannel(ch);
        }
        Notification.Builder nb = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? new Notification.Builder(this, channelId)
            : new Notification.Builder(this);
        Notification n = nb
            .setContentTitle("ala ladj")
            .setContentText("الأيقونة العائمة نشطة")
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .build();
        startForeground(77, n);
    }

    @Override
    public void onDestroy() {
        if (wm != null && bubble != null) {
            try { wm.removeView(bubble); } catch (Exception ignored) {}
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
"""
(java_dir / "OverlayService.java").write_text(overlay_java, encoding="utf-8")

# 3) تحديث MainActivity.java
main_java = """package com.alaladj.texapp;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        WebView webView = getBridge().getWebView();
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                runOnUiThread(() -> request.grant(request.getResources()));
            }
        });

        webView.addJavascriptInterface(new AndroidRootBridge(), "AndroidRoot");
    }

    public class AndroidRootBridge {
        @JavascriptInterface
        public void requestMicPermission() {
            runOnUiThread(() -> {
                if (ContextCompat.checkSelfPermission(MainActivity.this, Manifest.permission.RECORD_AUDIO)
                        != PackageManager.PERMISSION_GRANTED) {
                    ActivityCompat.requestPermissions(
                        MainActivity.this,
                        new String[]{Manifest.permission.RECORD_AUDIO},
                        101
                    );
                }
            });
        }

        @JavascriptInterface
        public void requestOverlayPermission() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(MainActivity.this)) {
                    Intent intent = new Intent(
                        Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:" + getPackageName())
                    );
                    startActivity(intent);
                }
            });
        }

        @JavascriptInterface
        public void setOverlayState(String label, boolean busy) {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(MainActivity.this)) {
                    requestOverlayPermission();
                    return;
                }
                Intent svc = new Intent(MainActivity.this, OverlayService.class);
                svc.putExtra(OverlayService.EXTRA_LABEL, label);
                svc.putExtra(OverlayService.EXTRA_BUSY, busy);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(svc);
                } else {
                    startService(svc);
                }
            });
        }

        @JavascriptInterface
        public void exec(String cmd) {
            if (cmd == null) return;
            if (cmd.contains("android.intent.action.VIEW") && cmd.contains("-d \"")) {
                int s = cmd.indexOf("-d \"") + 4;
                int e = cmd.indexOf("\"", s);
                if (e > s) {
                    String url = cmd.substring(s, e);
                    runOnUiThread(() -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))));
                }
            }
        }
    }
}
"""
(java_dir / "MainActivity.java").write_text(main_java, encoding="utf-8")
print("Patched Android successfully.")
