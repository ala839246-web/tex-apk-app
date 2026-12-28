import glob

files = glob.glob("android/**/MainActivity.java", recursive=True)
print("Found Java files:", files)
if not files:
    raise SystemExit("No MainActivity.java found")

p = files[0]
code = open(p, "r", encoding="utf-8").read()

java_code = """package com.voip1.app;

import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;
import java.io.BufferedReader;
import java.io.InputStreamReader;

public class MainActivity extends BridgeActivity {
    private static final String TAG = "AlaRootBridge";
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        scheduleRootBridge();
    }

    @Override
    public void onStart() {
        super.onStart();
        scheduleRootBridge();
    }

    private void scheduleRootBridge() {
        attachRootBridge();
        mainHandler.postDelayed(this::attachRootBridge, 500);
        mainHandler.postDelayed(this::attachRootBridge, 1500);
    }

    private void attachRootBridge() {
        runOnUiThread(() -> {
            try {
                if (this.bridge == null || this.bridge.getWebView() == null) {
                    Log.w(TAG, "Bridge or WebView not ready yet");
                    return;
                }
                WebView wv = this.bridge.getWebView();
                wv.getSettings().setJavaScriptEnabled(true);
                wv.removeJavascriptInterface("AndroidRoot");
                wv.addJavascriptInterface(new RootInterface(), "AndroidRoot");
                Log.i(TAG, "AndroidRoot attached successfully");
            } catch (Exception e) {
                Log.e(TAG, "Failed to attach AndroidRoot", e);
            }
        });
    }

    public static class RootInterface {
        @JavascriptInterface
        public String exec(String cmd) {
            try {
                Process proc = Runtime.getRuntime().exec(new String[]{"su", "-c", cmd});
                BufferedReader reader = new BufferedReader(new InputStreamReader(proc.getInputStream()));
                StringBuilder out = new StringBuilder();
                String line;
                while ((line = reader.readLine()) != null) {
                    out.append(line).append("\\n");
                }
                BufferedReader errReader = new BufferedReader(new InputStreamReader(proc.getErrorStream()));
                String errLine;
                while ((errLine = errReader.readLine()) != null) {
                    out.append("STDERR: ").append(errLine).append("\\n");
                }
                proc.waitFor();
                return out.toString();
            } catch (Exception e) {
                return "ERR: " + e.getMessage();
            }
        }
    }
}
"""

open(p, "w", encoding="utf-8").write(java_code)
print("Replaced MainActivity.java cleanly:", p)
