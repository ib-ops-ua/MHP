package ua.mhp.traininggame;

import android.annotation.SuppressLint;
import android.annotation.TargetApi;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ImageView;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * Offline container for the WOW IHL learning game.
 *
 * <p>Privacy contract: the app declares no permissions and has no network access (no INTERNET
 * permission, and {@link AssetOrigin} answers every non-bundled URL locally). All data stays on
 * the device. The only data leaving the app is a progress file the learner saves explicitly
 * through the system file picker.
 *
 * <p>JavaScript bridge {@code window.MHPAndroid} (methods run on a WebView thread):
 * <ul>
 *   <li>{@code readProgress()} / {@code writeProgress(json)} — durable progress storage;</li>
 *   <li>{@code setCanGoBack(bool)} — whether the web app consumes the next Back gesture;</li>
 *   <li>{@code exportProgress(json)} / {@code importProgress()} — system file picker, no permissions;</li>
 *   <li>{@code openDocument(id)} / {@code openDocumentAt(id, page, lang)} — library PDFs in the in-app
 *       reader ({@link PdfViewerActivity}); {@code saveDocument(id)} — save through the file picker;</li>
 *   <li>{@code appVersion()}.</li>
 * </ul>
 * Results of asynchronous calls arrive as {@code window.WOWHostEvents.dispatch(type, payload)}.
 * Back gestures call {@code window.MHPBack()}, which returns {@code true} when it handled them.
 */
public final class MainActivity extends Activity {
    private static final String TAG = "WOW";
    private static final String HOME = AssetOrigin.ORIGIN + "index.html";
    private static final int REQ_EXPORT = 41;
    private static final int REQ_IMPORT = 42;
    /** Saving library PDFs: REQ_SAVE_DOC + index in {@link LibraryDocs#all}. */
    private static final int REQ_SAVE_DOC = 100;
    private static final int MAX_DOCS = 200;
    private static final int BACKGROUND = Color.rgb(11, 22, 32); // #0B1620, matches the web theme
    /** Two renderer crashes within this window stop automatic reloads (avoids a crash loop). */
    private static final long CRASH_WINDOW_MS = 30_000;
    private static final String STATE_LAST_CRASH = "lastRendererCrash";

    private FrameLayout root;
    private WebView web;
    private AssetOrigin assets;
    private ProgressFile progress;
    private BackHandler backHandler;
    private boolean debuggable;

    private volatile boolean canGoBack;
    private static final long SPLASH_MAX_MS = 8000;
    private boolean pageReady;
    /** Launch screen over the WebView until the first screen of the app is drawn. */
    private View splash;
    private final List<String> pendingEvents = new ArrayList<>();
    private long lastRendererCrash;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        debuggable = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        lastRendererCrash = state != null ? state.getLong(STATE_LAST_CRASH, 0) : 0;
        assets = new AssetOrigin(getAssets());
        progress = new ProgressFile(this, "progress.json", true, ProgressFile.MAX_CHARS);

        root = new FrameLayout(this);
        root.setBackgroundColor(BACKGROUND);
        setContentView(root);
        setUpWindow();
        if (Build.VERSION.SDK_INT >= 33) backHandler = new BackHandler(this);
        createWebView();
        showSplash();
        web.loadUrl(HOME);
    }

    private void showSplash() {
        FrameLayout box = new FrameLayout(this);
        box.setBackgroundColor(BACKGROUND);
        box.setClickable(true); // nothing underneath can be tapped while it is shown
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.ic_launcher_foreground);
        int size = Math.round(192 * getResources().getDisplayMetrics().density);
        box.addView(logo, new FrameLayout.LayoutParams(size, size, Gravity.CENTER));
        root.addView(box, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        splash = box;
        root.postDelayed(this::hideSplash, SPLASH_MAX_MS); // never stuck behind the launch screen
    }

    private void hideSplash() {
        View s = splash;
        if (s == null) return;
        splash = null;
        s.animate().alpha(0f).setDuration(160).withEndAction(() -> root.removeView(s)).start();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putLong(STATE_LAST_CRASH, lastRendererCrash);
    }

    // ---------------------------------------------------------------- window and insets

    @SuppressWarnings("deprecation") // bar colours only matter below Android 15
    private void setUpWindow() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            setUpEdgeToEdge(w);
        } else {
            // Android 8–10: classic layout; adjustResize already makes room for the keyboard.
            w.setStatusBarColor(BACKGROUND);
            w.setNavigationBarColor(BACKGROUND);
        }
    }

    /**
     * Edge-to-edge (mandatory from Android 15): draw behind the bars and pad the content by the
     * bar, cutout and keyboard insets ourselves.
     */
    @TargetApi(30)
    @SuppressWarnings("deprecation")
    private void setUpEdgeToEdge(Window w) {
        w.setDecorFitsSystemWindows(false);
        w.setStatusBarColor(Color.TRANSPARENT);
        w.setNavigationBarColor(Color.TRANSPARENT);
        WindowManager.LayoutParams lp = w.getAttributes();
        lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS;
        w.setAttributes(lp);
        WindowInsetsController bars = w.getInsetsController();
        if (bars != null) {
            // Dark UI: light status and navigation icons.
            bars.setSystemBarsAppearance(0, WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                    | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS);
        }
        root.setOnApplyWindowInsetsListener(MainActivity::applyInsets);
    }

    @TargetApi(30)
    private static WindowInsets applyInsets(View v, WindowInsets insets) {
        Insets safe = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
        Insets ime = insets.getInsets(WindowInsets.Type.ime());
        v.setPadding(safe.left, safe.top, safe.right, Math.max(safe.bottom, ime.bottom));
        return WindowInsets.CONSUMED;
    }

    // ---------------------------------------------------------------- WebView

    @SuppressLint({"SetJavaScriptEnabled", "JavascriptInterface"})
    private void createWebView() {
        // Only debug builds and the CI "qa" build (release code + CI test key, emulators only) can be
        // inspected. The "tester" and "release" builds cannot: CI checks that no DevTools socket opens.
        WebView.setWebContentsDebuggingEnabled(debuggable || BuildConfig.WEB_DEBUG);
        web = new WebView(this);
        web.setBackgroundColor(BACKGROUND);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false); // assets come from AssetOrigin
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setSupportMultipleWindows(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setMediaPlaybackRequiresUserGesture(true);
        // Safe Browsing stays at the system default (on), security audit 11.12.2026 (P1-04). The
        // app loads only its own bundled origin (AssetOrigin), which has nothing to look up, and
        // every other URL is refused locally, so leaving it on costs nothing offline.
        s.setTextZoom(textZoom());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage m) {
                if (debuggable) Log.d(TAG, m.message() + " @" + m.sourceId() + ":" + m.lineNumber());
                return true;
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                return assets.handle(req.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                return !AssetOrigin.isOwn(req.getUrl()); // stay inside the app; no browser, no network
            }

            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                pageReady = false;
                setCanGoBackOnUi(false);
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (!HOME.equals(url)) return;
                pageReady = true;
                root.postDelayed(MainActivity.this::hideSplash, 1500); // an older page that never says it is ready
                for (String js : pendingEvents) view.evaluateJavascript(js, null);
                pendingEvents.clear();
            }

            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                // The renderer crashed or was killed for memory. Progress is already on disk.
                Log.w(TAG, "WebView renderer gone, crash=" + detail.didCrash());
                root.removeView(web);
                web.destroy();
                web = null;
                long now = SystemClock.elapsedRealtime();
                boolean repeated = lastRendererCrash != 0 && now - lastRendererCrash < CRASH_WINDOW_MS;
                lastRendererCrash = now;
                if (repeated) showCrashScreen();
                else recreate();
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(), "MHPAndroid");
        root.addView(web, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
    }

    /** Native fallback after repeated renderer crashes: explain and let the learner retry. */
    private void showCrashScreen() {
        boolean uk = !"en".equals(Locale.getDefault().getLanguage());
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        int pad = Math.round(24 * getResources().getDisplayMetrics().density);
        box.setPadding(pad, pad, pad, pad);
        TextView msg = new TextView(this);
        msg.setTextColor(Color.WHITE);
        msg.setTextSize(18);
        msg.setGravity(Gravity.CENTER);
        msg.setText(uk
                ? "Не вдалося відкрити гру. Прогрес збережено.\nСпробуйте ще раз або перезапустіть телефон."
                : "The game could not be opened. Your progress is saved.\nTry again or restart the phone.");
        Button retry = new Button(this);
        retry.setText(uk ? "Спробувати ще раз" : "Try again");
        retry.setOnClickListener(v -> recreate());
        box.addView(msg);
        box.addView(retry);
        root.addView(box, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
    }

    /** Follows the system font size, clamped so the current layout still fits a 6" phone. */
    private int textZoom() {
        float scale = getResources().getConfiguration().fontScale;
        return Math.round(Math.max(0.85f, Math.min(1.3f, scale)) * 100);
    }

    @Override
    public void onConfigurationChanged(Configuration config) {
        super.onConfigurationChanged(config);
        if (web != null) web.getSettings().setTextZoom(textZoom());
    }

    /** Sends an event to the page; events raised before the page has loaded are queued. */
    private void dispatchToWeb(String type, String payload) {
        String js = "window.WOWHostEvents&&window.WOWHostEvents.dispatch(" + JSONObject.quote(type) + ","
                + (payload == null ? "null" : JSONObject.quote(payload)) + ")";
        if (web != null && pageReady) web.evaluateJavascript(js, null);
        else pendingEvents.add(js);
    }

    // ---------------------------------------------------------------- Back navigation

    /** Called for every Back gesture/press while the web app said it can go back. */
    private void backToWeb() {
        if (web == null || !pageReady) {
            moveTaskToBack(true);
            return;
        }
        web.evaluateJavascript("(function(){try{return window.MHPBack?window.MHPBack()===true:false}"
                + "catch(e){return false}})()", handled -> {
            if (!"true".equals(handled)) moveTaskToBack(true);
        });
    }

    private void setCanGoBackOnUi(boolean value) {
        canGoBack = value;
        if (backHandler != null) backHandler.setEnabled(value);
    }

    /**
     * Android 8–12: classic Back key. From Android 13 {@link BackHandler} (OnBackInvokedCallback)
     * handles gestures, so lint's GestureBackNavigation warning does not apply here.
     */
    @Override
    @SuppressWarnings("deprecation")
    @SuppressLint("GestureBackNavigation")
    public void onBackPressed() {
        if (canGoBack) backToWeb();
        else super.onBackPressed();
    }

    /**
     * Android 13+: a callback is registered only while the web app has somewhere to go back to,
     * so on the home screen the system plays its predictive "back to home" animation.
     */
    @TargetApi(33)
    private static final class BackHandler {
        private final Activity activity;
        private final OnBackInvokedCallback callback;
        private boolean registered;

        BackHandler(MainActivity activity) {
            this.activity = activity;
            this.callback = activity::backToWeb;
        }

        void setEnabled(boolean enabled) {
            if (enabled == registered) return;
            OnBackInvokedDispatcher d = activity.getOnBackInvokedDispatcher();
            if (enabled) d.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, callback);
            else d.unregisterOnBackInvokedCallback(callback);
            registered = enabled;
        }
    }

    // ---------------------------------------------------------------- Export / import (SAF)

    private void startExport() {
        String day = new SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(new Date());
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("application/json")
                .putExtra(Intent.EXTRA_TITLE, "MHP-progress-" + day + ".json");
        try {
            startActivityForResult(i, REQ_EXPORT);
        } catch (ActivityNotFoundException e) {
            dispatchToWeb("export", "unsupported");
        }
    }

    private void startImport() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/json", "text/plain", "application/octet-stream"});
        try {
            startActivityForResult(i, REQ_IMPORT);
        } catch (ActivityNotFoundException e) {
            dispatchToWeb("import-error", "unsupported");
        }
    }

    // ---------------------------------------------------------------- Library PDFs

    /** Library PDFs open in the app's own reader (11.12.2026); it offers «other app» itself. */
    private void openDocument(String id, int page, String lang) {
        if (!LibraryDocs.known(this, id)) return;
        try {
            startActivity(PdfViewerActivity.intent(this, id, Math.max(0, Math.min(page, 9999)), "en".equals(lang) ? "en" : "uk"));
            dispatchToWeb("doc", "opened");
        } catch (RuntimeException e) {
            Log.w(TAG, "open document", e);
            dispatchToWeb("doc", "failed");
        }
    }

    private void saveDocument(String id) {
        int idx = java.util.Arrays.asList(LibraryDocs.all(this)).indexOf(id);
        if (idx < 0 || idx >= MAX_DOCS) return;
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("application/pdf")
                .putExtra(Intent.EXTRA_TITLE, LibraryDocs.fileName(id));
        try {
            startActivityForResult(i, REQ_SAVE_DOC + idx);
        } catch (ActivityNotFoundException e) {
            dispatchToWeb("doc", "unsupported");
        }
    }

    private void finishSaveDocument(String id, Uri uri) {
        if (uri == null) {
            dispatchToWeb("doc", "cancelled");
            return;
        }
        try (InputStream in = LibraryDocs.open(this, id); OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
            if (out == null) throw new IOException("no stream");
            LibraryDocs.copy(in, out);
            dispatchToWeb("doc", "saved");
        } catch (IOException | RuntimeException e) {
            Log.w(TAG, "save document", e);
            dispatchToWeb("doc", "failed");
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        Uri uri = resultCode == RESULT_OK && data != null ? data.getData() : null;
        int doc = requestCode - REQ_SAVE_DOC;
        if (doc >= 0 && doc < MAX_DOCS) {
            String[] all = LibraryDocs.all(this);
            if (doc < all.length) finishSaveDocument(all[doc], uri);
            else dispatchToWeb("doc", "failed");
            return;
        }
        if (requestCode == REQ_EXPORT) {
            if (uri == null) {
                dispatchToWeb("export", "cancelled");
                return;
            }
            // Always export what is on disk: survives process death while the picker was open.
            try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                String json = progress.read();
                if (out == null || json.isEmpty()) throw new IOException("nothing to export");
                out.write(json.getBytes(StandardCharsets.UTF_8));
                dispatchToWeb("export", "saved");
            } catch (IOException | RuntimeException e) {
                dispatchToWeb("export", "failed");
            }
        } else if (requestCode == REQ_IMPORT) {
            if (uri == null) {
                dispatchToWeb("import-error", "cancelled");
                return;
            }
            try (InputStream in = getContentResolver().openInputStream(uri)) {
                if (in == null) throw new IOException("no stream");
                ByteArrayOutputStream buf = new ByteArrayOutputStream();
                byte[] chunk = new byte[16384];
                for (int n; (n = in.read(chunk)) > 0; ) {
                    buf.write(chunk, 0, n);
                    if (buf.size() > ProgressFile.MAX_CHARS * 2) throw new IOException("too large");
                }
                dispatchToWeb("import", buf.toString("UTF-8"));
            } catch (IOException | RuntimeException e) {
                dispatchToWeb("import-error", "unreadable");
            }
        }
    }

    // ---------------------------------------------------------------- JavaScript bridge

    /** Every method validates its input; the bridge is reachable from all frames of the page. */
    private final class Bridge {
        @JavascriptInterface
        public String readProgress() {
            return progress.read();
        }

        @JavascriptInterface
        public boolean writeProgress(String data) {
            return progress.write(data);
        }

        @JavascriptInterface
        public void setCanGoBack(boolean value) {
            runOnUiThread(() -> setCanGoBackOnUi(value));
        }

        @JavascriptInterface
        public void exportProgress() {
            runOnUiThread(MainActivity.this::startExport);
        }

        @JavascriptInterface
        public void importProgress() {
            runOnUiThread(MainActivity.this::startImport);
        }

        @JavascriptInterface
        public void openDocument(String id) {
            openDocumentAt(id, 0, null);
        }

        /** The same, at a page (from a full-text search hit), with the interface language. */
        @JavascriptInterface
        public void openDocumentAt(String id, int page, String lang) {
            if (LibraryDocs.known(MainActivity.this, id)) runOnUiThread(() -> MainActivity.this.openDocument(id, page, lang));
        }

        @JavascriptInterface
        public void saveDocument(String id) {
            if (LibraryDocs.known(MainActivity.this, id)) runOnUiThread(() -> MainActivity.this.saveDocument(id));
        }

        /** The page has drawn its first screen: the launch screen can go. */
        @JavascriptInterface
        public void appReady() {
            runOnUiThread(MainActivity.this::hideSplash);
        }

        @JavascriptInterface
        public String appVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }
    }

    // ---------------------------------------------------------------- lifecycle

    @Override
    protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (backHandler != null) backHandler.setEnabled(false);
        if (web != null) {
            root.removeView(web);
            web.removeJavascriptInterface("MHPAndroid");
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
