import glob
import os

java_files = glob.glob("android/**/MainActivity.java", recursive=True)
if not java_files:
    raise SystemExit("No MainActivity.java found")

main_path = java_files[0]
pkg_dir = os.path.dirname(main_path)

pkg_name = "com.voip1.app"
with open(main_path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line.startswith("package ") and line.endswith(";"):
            pkg_name = line[len("package "):-1].strip()
            break

service_java = f"""package {pkg_name};

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Locale;

public class FloatingOverlayService extends Service {{
    private WindowManager wm;
    private View bubbleView;
    private LinearLayout panelView;
    private boolean panelOpen = false;
    private boolean voiceLoopActive = false;
    private SpeechRecognizer speechRecognizer;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextView statusText;

    @Override
    public void onCreate() {{
        super.onCreate();
        startForegroundCompat();
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        createBubble();
        initSpeech();
    }}

    private void startForegroundCompat() {{
        String channelId = "ala_overlay_channel";
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {{
            NotificationChannel ch = new NotificationChannel(
                channelId, "Ala Overlay", NotificationManager.IMPORTANCE_LOW
            );
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) nm.createNotificationChannel(ch);
        }}
        Notification.Builder nb = (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            ? new Notification.Builder(this, channelId)
            : new Notification.Builder(this);
        nb.setContentTitle("ala ladj")
          .setContentText("الأيقونة العائمة والتحكم الصوتي نشطان")
          .setSmallIcon(android.R.drawable.ic_menu_compass);
        startForeground(101, nb.build());
    }}

    private int overlayType() {{
        return (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O)
            ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            : WindowManager.LayoutParams.TYPE_PHONE;
    }}

    private void initSpeech() {{
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return;
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
        speechRecognizer.setRecognitionListener(new RecognitionListener() {{
            @Override public void onReadyForSpeech(Bundle params) {{ setStatus("🎙️ استمع..."); }}
            @Override public void onBeginningOfSpeech() {{ setStatus("🗣️ يتحدث..."); }}
            @Override public void onRmsChanged(float rmsdB) {{}}
            @Override public void onBufferReceived(byte[] buffer) {{}}
            @Override public void onEndOfSpeech() {{ setStatus("⏳ تحليل..."); }}
            @Override public void onError(int error) {{
                setStatus("⚠️ خطأ صوت " + error);
                if (voiceLoopActive) handler.postDelayed(() -> startListeningOnce(), 1200);
            }}
            @Override public void onResults(Bundle results) {{
                ArrayList<String> matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                if (matches != null && !matches.isEmpty()) {{
                    String cmd = matches.get(0);
                    setStatus("أمر: " + cmd);
                    handleVoiceCommand(cmd);
                }}
                if (voiceLoopActive) handler.postDelayed(() -> startListeningOnce(), 700);
            }}
            @Override public void onPartialResults(Bundle partialResults) {{}}
            @Override public void onEvent(int eventType, Bundle params) {{}}
        }});
    }}

    private void startListeningOnce() {{
        if (speechRecognizer == null) initSpeech();
        if (speechRecognizer == null) return;
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ar-DZ");
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        try {{
            speechRecognizer.cancel();
            speechRecognizer.startListening(intent);
        }} catch (Exception e) {{
            toast("فشل تشغيل الميكروفون: " + e.getMessage());
        }}
    }}

    private void handleVoiceCommand(String raw) {{
        String text = raw.trim();
        String lower = text.toLowerCase(Locale.ROOT);

        if (lower.contains("github") || text.contains("جيت هب") || text.contains("قت هوب")) {{
            runRoot("am start -a android.intent.action.VIEW -d \\"https://github.com\\"");
        }} else if (text.contains("إعدادات") || text.contains("اعدادات")) {{
            runRoot("am start -a android.settings.SETTINGS");
        }} else if (text.startsWith("اتصل ") || text.startsWith("اتصل ب") || lower.startsWith("call ")) {{
            String digits = text.replaceAll("[^0-9+]", "");
            if (!digits.isEmpty()) {{
                runRoot("am start -a android.intent.action.CALL -d tel:" + digits);
            }} else {{
                toast("اذكر رقم الهاتف بعد كلمة اتصل");
            }}
        }} else if (text.startsWith("اكتب ") || text.startsWith("أكتب ") || text.contains("انسخ ")) {{
            String content = text.replaceFirst("^(اكتب|أكتب|انسخ)\\s*(بـ|ب)?\\s*", "");
            copyAndPaste(content);
        }} else if (text.contains("انقر") || text.contains("اضغط")) {{
            runRoot("input tap 540 1200");
        }} else if (text.contains("حلزوني") || text.contains("اسحب")) {{
            runRoot("input swipe 500 800 500 400 200 && input swipe 500 400 800 400 200");
        }} else if (text.contains("رجوع")) {{
            runRoot("input keyevent 4");
        }} else if (text.startsWith("نفذ ")) {{
            runRoot(text.replaceFirst("^نفذ\\s+", ""));
        }} else {{
            copyToClipboard(text);
            toast("تم نسخ النص: " + text);
        }}
    }}

    private void copyToClipboard(String text) {{
        handler.post(() -> {{
            ClipboardManager cm = (ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            if (cm != null) {{
                cm.setPrimaryClip(ClipData.newPlainText("ala_cmd", text));
            }}
        }});
    }}

    private void copyAndPaste(String text) {{
        copyToClipboard(text);
        handler.postDelayed(() -> runRoot("input keyevent 279"), 350);
    }}

    private void createBubble() {{
        TextView tv = new TextView(this);
        tv.setText("⚡");
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
        tv.setGravity(Gravity.CENTER);
        tv.setTextColor(Color.WHITE);

        GradientDrawable bg = new GradientDrawable();
        bg.setShape(GradientDrawable.OVAL);
        bg.setColor(Color.parseColor("#131b2e"));
        bg.setStroke(3, Color.parseColor("#00e5ff"));
        tv.setBackground(bg);

        int size = dp(52);
        WindowManager.LayoutParams params = new WindowManager.LayoutParams(
            size, size, overlayType(),
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        );
        params.gravity = Gravity.TOP | Gravity.START;
        params.x = dp(16);
        params.y = dp(220);

        tv.setOnTouchListener(new View.OnTouchListener() {{
            private int initialX, initialY;
            private float initialTouchX, initialTouchY;
            private boolean moved;

            @Override
            public boolean onTouch(View v, MotionEvent event) {{
                switch (event.getAction()) {{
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
                        wm.updateViewLayout(bubbleView, params);
                        return true;
                    case MotionEvent.ACTION_UP:
                        if (!moved) togglePanel(params.x, params.y + size + dp(8));
                        return true;
                }}
                return false;
            }}
        }});

        bubbleView = tv;
        wm.addView(bubbleView, params);
    }}

    private void togglePanel(int x, int y) {{
        if (panelOpen && panelView != null) {{
            wm.removeView(panelView);
            panelView = null;
            panelOpen = false;
            return;
        }}

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(10), dp(10), dp(10), dp(10));
        GradientDrawable bg = new GradientDrawable();
        bg.setCornerRadius(dp(12));
        bg.setColor(Color.parseColor("#F00b0f19"));
        bg.setStroke(2, Color.parseColor("#00e5ff"));
        box.setBackground(bg);

        statusText = new TextView(this);
        statusText.setText(voiceLoopActive ? "🎙️ وضع الصوت المستمر: مفعل" : "جاهز للأوامر");
        statusText.setTextColor(Color.parseColor("#00e676"));
        statusText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        box.addView(statusText);

        EditText cmdInput = new EditText(this);
        cmdInput.setHint("أمر / نص / رقم اتصال...");
        cmdInput.setTextColor(Color.WHITE);
        cmdInput.setHintTextColor(Color.GRAY);
        cmdInput.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        cmdInput.setInputType(InputType.TYPE_CLASS_TEXT);
        box.addView(cmdInput);

        box.addView(makeBtn(voiceLoopActive ? "إيقاف الصوت المستمر" : "تشغيل الصوت المستمر 🎙️", () -> {{
            voiceLoopActive = !voiceLoopActive;
            if (voiceLoopActive) {{
                setStatus("🎙️ وضع الصوت المستمر: مفعل");
                startListeningOnce();
            }} else {{
                setStatus("تم إيقاف الصوت");
                if (speechRecognizer != null) speechRecognizer.stopListening();
            }}
            togglePanel(x, y);
        }}));

        box.addView(makeBtn("تنفيذ الأمر المكتوب", () -> {{
            String val = cmdInput.getText().toString().trim();
            if (!val.isEmpty()) handleVoiceCommand(val);
        }}));

        box.addView(makeBtn("فتح GitHub", () -> runRoot("am start -a android.intent.action.VIEW -d \\"https://github.com\\"")));
        box.addView(makeBtn("نقرة وسط (Game)", () -> runRoot("input tap 540 1200")));
        box.addView(makeBtn("سحب حلزوني", () -> runRoot("input swipe 500 800 500 400 200 && input swipe 500 400 800 400 200")));
        box.addView(makeBtn("رجوع Back", () -> runRoot("input keyevent 4")));
        box.addView(makeBtn("فتح التطبيق", () -> {{
            Intent i = getPackageManager().getLaunchIntentForPackage(getPackageName());
            if (i != null) {{
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            }}
            togglePanel(0, 0);
        }}));
        box.addView(makeBtn("إخفاء الأيقونة", () -> {{
            voiceLoopActive = false;
            stopSelf();
        }}));

        WindowManager.LayoutParams p = new WindowManager.LayoutParams(
            dp(220), WindowManager.LayoutParams.WRAP_CONTENT, overlayType(),
            WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT
        );
        p.gravity = Gravity.TOP | Gravity.START;
        p.x = Math.max(dp(10), x);
        p.y = Math.max(dp(40), y);

        panelView = box;
        wm.addView(panelView, p);
        panelOpen = true;
    }}

    private void setStatus(String s) {{
        handler.post(() -> {{
            if (statusText != null) statusText.setText(s);
        }});
    }}

    private Button makeBtn(String label, Runnable action) {{
        Button b = new Button(this);
        b.setText(label);
        b.setTextColor(Color.parseColor("#00e5ff"));
        b.setBackgroundColor(Color.parseColor("#131b2e"));
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
        );
        lp.topMargin = dp(4);
        b.setLayoutParams(lp);
        b.setOnClickListener(v -> action.run());
        return b;
    }}

    private void runRoot(String cmd) {{
        new Thread(() -> {{
            String out = "OK";
            try {{
                Process proc = Runtime.getRuntime().exec(new String[]{{"su", "-c", cmd}});
                BufferedReader br = new BufferedReader(new InputStreamReader(proc.getInputStream()));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = br.readLine()) != null) sb.append(line);
                proc.waitFor();
                if (sb.length() > 0) out = sb.toString();
            }} catch (Exception e) {{
                out = "ERR: " + e.getMessage();
            }}
            toast(out);
        }}).start();
    }}

    private void toast(String msg) {{
        handler.post(() -> Toast.makeText(this, msg, Toast.LENGTH_SHORT).show());
    }}

    private int dp(int v) {{
        return (int) TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()
        );
    }}

    @Override
    public void onDestroy() {{
        voiceLoopActive = false;
        if (speechRecognizer != null) {{
            try {{ speechRecognizer.destroy(); }} catch (Exception ignored) {{}}
        }}
        if (panelView != null) {{
            try {{ wm.removeView(panelView); }} catch (Exception ignored) {{}}
        }}
        if (bubbleView != null) {{
            try {{ wm.removeView(bubbleView); }} catch (Exception ignored) {{}}
        }}
        super.onDestroy();
    }}

    @Override
    public IBinder onBind(Intent intent) {{ return null; }}
}}
"""

service_path = os.path.join(pkg_dir, "FloatingOverlayService.java")
with open(service_path, "w", encoding="utf-8") as f:
    f.write(service_java)

main_java = f"""package {pkg_name};

import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;
import java.io.BufferedReader;
import java.io.InputStreamReader;

public class MainActivity extends BridgeActivity {{
    private static final String TAG = "AlaRootBridge";
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @Override
    public void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);
        scheduleRootBridge();
    }}

    @Override
    public void onResume() {{
        super.onResume();
        scheduleRootBridge();
    }}

    private void scheduleRootBridge() {{
        attachRootBridge();
        mainHandler.postDelayed(this::attachRootBridge, 500);
        mainHandler.postDelayed(this::attachRootBridge, 1500);
    }}

    private void attachRootBridge() {{
        runOnUiThread(() -> {{
            try {{
                if (this.bridge == null || this.bridge.getWebView() == null) return;
                WebView wv = this.bridge.getWebView();
                wv.getSettings().setJavaScriptEnabled(true);
                wv.removeJavascriptInterface("AndroidRoot");
                wv.addJavascriptInterface(new RootInterface(), "AndroidRoot");
                Log.i(TAG, "AndroidRoot attached");
            }} catch (Exception e) {{
                Log.e(TAG, "Attach error", e);
            }}
        }});
    }}

    public class RootInterface {{
        @JavascriptInterface
        public String exec(String cmd) {{
            try {{
                Process proc = Runtime.getRuntime().exec(new String[]{{"su", "-c", cmd}});
                BufferedReader reader = new BufferedReader(new InputStreamReader(proc.getInputStream()));
                StringBuilder out = new StringBuilder();
                String line;
                while ((line = reader.readLine()) != null) out.append(line).append("\\n");
                proc.waitFor();
                return out.toString();
            }} catch (Exception e) {{
                return "ERR: " + e.getMessage();
            }}
        }}

        @JavascriptInterface
        public String startOverlay() {{
            runOnUiThread(() -> {{
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(MainActivity.this)) {{
                    Intent intent = new Intent(
                        Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:" + getPackageName())
                    );
                    startActivity(intent);
                    return;
                }}
                Intent svc = new Intent(MainActivity.this, FloatingOverlayService.class);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {{
                    startForegroundService(svc);
                }} else {{
                    startService(svc);
                }}
            }});
            return "OVERLAY_REQUESTED";
        }}
    }}
}}
"""

with open(main_path, "w", encoding="utf-8") as f:
    f.write(main_java)

for manifest in glob.glob("android/**/AndroidManifest.xml", recursive=True):
    txt = open(manifest, "r", encoding="utf-8").read()
    perm = '<uses-permission android:name="android.permission.CALL_PHONE" />'
    if perm not in txt and "<application" in txt:
        txt = txt.replace("<application", perm + "\n    <application", 1)
    svc_tag = f'<service android:name="{pkg_name}.FloatingOverlayService" android:exported="false" android:foregroundServiceType="dataSync" />'
    if "FloatingOverlayService" not in txt and "</application>" in txt:
        txt = txt.replace("</application>", "    " + svc_tag + "\n    </application>", 1)
    open(manifest, "w", encoding="utf-8").write(txt)
    print("Updated manifest:", manifest)

print("Injected voice-enabled overlay + root bridge for package:", pkg_name)
