import glob

files = glob.glob("android/**/MainActivity.java", recursive=True) + glob.glob("android/**/MainActivity.kt", recursive=True)
print("Found files:", files)
if not files:
    raise SystemExit("No MainActivity found under android/")

p = files[0]
code = open(p, "r", encoding="utf-8").read()

if p.endswith(".java") and "AndroidRoot" not in code:
    bridge = """
private void setupRootBridge() {
    try {
        com.getcapacitor.Bridge b = this.getBridge();
        android.webkit.WebView wv = (b != null) ? b.getWebView() : null;
        if (wv == null) return;
        wv.getSettings().setJavaScriptEnabled(true);
        wv.addJavascriptInterface(new Object() {
            @android.webkit.JavascriptInterface
            public String exec(String cmd) {
                try {
                    Process proc = Runtime.getRuntime().exec(new String[]{"su", "-c", cmd});
                    java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(proc.getInputStream()));
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = r.readLine()) != null) sb.append(line).append("\\n");
                    proc.waitFor();
                    return sb.toString();
                } catch (Exception e) {
                    return "ERR: " + e.getMessage();
                }
            }
        }, "AndroidRoot");
    } catch (Exception ignored) {}
}
"""
    if "super.onCreate(" in code:
        code = code.replace("super.onCreate(savedInstanceState);", "super.onCreate(savedInstanceState);\n        setupRootBridge();", 1)
        idx = code.rfind("}")
        if idx != -1:
            code = code[:idx] + bridge + "\n}\n"
    open(p, "w", encoding="utf-8").write(code)
    print("Patched Java:", p)

elif p.endswith(".kt") and "AndroidRoot" not in code:
    bridge = """
private fun setupRootBridge() {
    try {
        val wv = this.bridge?.webView ?: return
        wv.settings.javaScriptEnabled = true
        wv.addJavascriptInterface(object : Any() {
            @android.webkit.JavascriptInterface
            fun exec(cmd: String): String {
                return try {
                    val proc = Runtime.getRuntime().exec(arrayOf("su", "-c", cmd))
                    val output = proc.inputStream.bufferedReader().readText()
                    proc.waitFor()
                    output
                } catch (e: Exception) {
                    "ERR: ${e.message}"
                }
            }
        }, "AndroidRoot")
    } catch (_: Exception) {}
}
"""
    if "super.onCreate(" in code:
        code = code.replace("super.onCreate(savedInstanceState)", "super.onCreate(savedInstanceState)\n        setupRootBridge()", 1)
        idx = code.rfind("}")
        if idx != -1:
            code = code[:idx] + bridge + "\n}\n"
    open(p, "w", encoding="utf-8").write(code)
    print("Patched Kotlin:", p)
