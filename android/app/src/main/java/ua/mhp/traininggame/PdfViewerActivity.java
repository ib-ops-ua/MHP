package ua.mhp.traininggame;

import android.annotation.SuppressLint;
import android.annotation.TargetApi;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.Matrix;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.text.TextUtils;
import android.util.Log;
import android.util.TypedValue;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.File;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * In-app reader for the library PDFs (owner request 11.12.2026: the PDF opened only in other apps).
 *
 * <p>Uses the system {@link PdfRenderer} (no third-party code, no permissions, no network). Only
 * PDFs bundled in the APK can be shown: the document id is checked by {@link LibraryDocs#known}.
 * One page at a time: pinch or double-tap to zoom, drag to move, swipe or ‹ › to turn pages.
 * «Інша програма» still hands the file to another PDF app for those who prefer one.
 */
public final class PdfViewerActivity extends Activity {
    static final String EXTRA_ID = "doc";
    static final String EXTRA_PAGE = "page";
    static final String EXTRA_LANG = "lang";
    private static final String TAG = "WOW";
    private static final String STATE_PAGE = "page";
    private static final int BACKGROUND = Color.rgb(11, 22, 32);
    private static final int BAR = Color.rgb(16, 30, 48);
    /** Largest page bitmap: about 24 MB, so even a 2 GB phone keeps one page comfortably. */
    private static final long MAX_PIXELS = 6_000_000L;

    /** PdfRenderer is not thread-safe: every call to it runs on this one thread. */
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private ParcelFileDescriptor fd;
    private PdfRenderer renderer;
    private volatile boolean closed;
    private String id;
    private boolean uk;
    private int page;
    private int count;
    private PageView view;
    private TextView counter;
    private TextView status;
    private Button prev;
    private Button next;

    static Intent intent(Context c, String id, int page, String lang) {
        return new Intent(c, PdfViewerActivity.class)
                .putExtra(EXTRA_ID, id)
                .putExtra(EXTRA_PAGE, page)
                .putExtra(EXTRA_LANG, lang);
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Intent in = getIntent();
        id = in.getStringExtra(EXTRA_ID);
        uk = !"en".equals(in.getStringExtra(EXTRA_LANG));
        if (!LibraryDocs.known(this, id)) {
            finish();
            return;
        }
        page = Math.max(0, state != null ? state.getInt(STATE_PAGE, 0) : in.getIntExtra(EXTRA_PAGE, 0));
        buildUi();
        worker.execute(this::open);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt(STATE_PAGE, page);
    }

    // ---------------------------------------------------------------- UI (no XML, like MainActivity)

    private int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private Button barButton(String text, String description) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(Color.WHITE);
        b.setTextSize(15);
        b.setBackgroundColor(Color.TRANSPARENT);
        b.setMinWidth(dp(48));
        b.setMinHeight(dp(48));
        b.setContentDescription(description);
        return b;
    }

    @SuppressWarnings("deprecation")
    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(BACKGROUND);

        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setBackgroundColor(BAR);
        Button back = barButton("←", uk ? "Назад" : "Back");
        back.setOnClickListener(v -> finish());
        TextView title = new TextView(this);
        title.setText(LibraryDocs.fileName(id));
        title.setTextColor(Color.rgb(226, 234, 242));
        title.setTextSize(15);
        title.setSingleLine(true);
        title.setEllipsize(TextUtils.TruncateAt.MIDDLE);
        Button other = barButton(uk ? "Інша програма" : "Other app", uk ? "Відкрити в іншій програмі" : "Open in another app");
        other.setTextSize(13);
        other.setOnClickListener(v -> openElsewhere());
        top.addView(back);
        top.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        top.addView(other);

        FrameLayout middle = new FrameLayout(this);
        view = new PageView(this);
        status = new TextView(this);
        status.setTextColor(Color.rgb(200, 214, 228));
        status.setTextSize(16);
        status.setGravity(Gravity.CENTER);
        status.setPadding(dp(24), dp(24), dp(24), dp(24));
        status.setText(uk ? "Відкриваю документ…" : "Opening the document…");
        middle.addView(view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        middle.addView(status, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        LinearLayout bottom = new LinearLayout(this);
        bottom.setOrientation(LinearLayout.HORIZONTAL);
        bottom.setGravity(Gravity.CENTER);
        bottom.setBackgroundColor(BAR);
        prev = barButton("‹", uk ? "Попередня сторінка" : "Previous page");
        prev.setTextSize(24);
        prev.setOnClickListener(v -> turn(-1));
        next = barButton("›", uk ? "Наступна сторінка" : "Next page");
        next.setTextSize(24);
        next.setOnClickListener(v -> turn(1));
        counter = new TextView(this);
        counter.setTextColor(Color.rgb(226, 234, 242));
        counter.setTextSize(15);
        counter.setGravity(Gravity.CENTER);
        counter.setMinWidth(dp(110));
        bottom.addView(prev);
        bottom.addView(counter);
        bottom.addView(next);

        root.addView(top, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(middle, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        root.addView(bottom, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        setContentView(root);
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) edgeToEdge(w, root);
        else {
            w.setStatusBarColor(BAR);
            w.setNavigationBarColor(BAR);
        }
        updateBar();
    }

    @TargetApi(30)
    @SuppressWarnings("deprecation")
    private static void edgeToEdge(Window w, View root) {
        w.setDecorFitsSystemWindows(false);
        w.setStatusBarColor(BAR);
        w.setNavigationBarColor(BAR);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            Insets safe = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            v.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            return WindowInsets.CONSUMED;
        });
    }

    private void updateBar() {
        counter.setText(count > 0 ? (page + 1) + " / " + count : "");
        prev.setEnabled(count > 0 && page > 0);
        next.setEnabled(count > 0 && page < count - 1);
        prev.setAlpha(prev.isEnabled() ? 1f : 0.35f);
        next.setAlpha(next.isEnabled() ? 1f : 0.35f);
        view.setContentDescription(count > 0
                ? (uk ? "Сторінка " + (page + 1) + " з " + count : "Page " + (page + 1) + " of " + count)
                : null);
    }

    private void turn(int delta) {
        int to = page + delta;
        if (count == 0 || to < 0 || to >= count) return;
        page = to;
        updateBar();
        worker.execute(() -> render(to));
    }

    // ---------------------------------------------------------------- rendering (worker thread)

    private void open() {
        try {
            File f = LibraryDocs.prepare(this, id);
            fd = ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
            renderer = new PdfRenderer(fd);
            int n = renderer.getPageCount();
            if (n <= 0) throw new IllegalStateException("empty document");
            runOnUiThread(() -> {
                count = n;
                if (page >= n) page = n - 1;
                updateBar();
            });
            render(Math.min(page, n - 1));
        } catch (Exception | OutOfMemoryError e) {
            Log.w(TAG, "pdf open", e);
            fail();
        }
    }

    private void render(int index) {
        if (closed || renderer == null) return;
        try (PdfRenderer.Page p = renderer.openPage(index)) {
            int target = Math.max(1080, Math.min(2400, 2 * getResources().getDisplayMetrics().widthPixels));
            float scale = (float) target / p.getWidth();
            long pixels = (long) (p.getWidth() * scale) * (long) (p.getHeight() * scale);
            if (pixels > MAX_PIXELS) scale *= (float) Math.sqrt((double) MAX_PIXELS / pixels);
            int w = Math.max(1, Math.round(p.getWidth() * scale)), h = Math.max(1, Math.round(p.getHeight() * scale));
            Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            bmp.eraseColor(Color.WHITE);
            p.render(bmp, null, null, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
            runOnUiThread(() -> {
                if (closed || index != page) {
                    bmp.recycle();
                    return;
                }
                status.setVisibility(View.GONE);
                view.show(bmp);
            });
        } catch (Exception | OutOfMemoryError e) {
            Log.w(TAG, "pdf page", e);
            fail();
        }
    }

    private void fail() {
        runOnUiThread(() -> {
            if (closed) return;
            status.setVisibility(View.VISIBLE);
            status.setText(uk
                    ? "Не вдалося показати документ.\nСпробуйте «Інша програма» або збережіть PDF."
                    : "The document could not be shown.\nTry «Other app» or save the PDF.");
        });
    }

    private void openElsewhere() {
        try {
            Uri uri = LibraryDocs.share(this, id);
            Intent i = new Intent(Intent.ACTION_VIEW).setDataAndType(uri, "application/pdf")
                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivity(Intent.createChooser(i, uk ? "Відкрити PDF" : "Open the PDF"));
        } catch (ActivityNotFoundException e) {
            status.setVisibility(View.VISIBLE);
            status.setText(uk ? "Немає іншої програми для PDF." : "No other PDF app found.");
        } catch (Exception e) {
            Log.w(TAG, "pdf elsewhere", e);
        }
    }

    @Override
    protected void onDestroy() {
        closed = true;
        if (view != null) view.show(null);
        worker.execute(() -> {
            try {
                if (renderer != null) renderer.close();
                if (fd != null) fd.close();
            } catch (Exception ignored) {
                // closing on the way out: nothing to report
            }
        });
        worker.shutdown();
        super.onDestroy();
    }

    // ---------------------------------------------------------------- one page with zoom and pan

    /** Fits the page to the width; pinch / double-tap zoom up to 5×; drag; horizontal swipe turns pages. */
    private final class PageView extends ImageView {
        private final Matrix m = new Matrix();
        private final ScaleGestureDetector pinch;
        private final GestureDetector gestures;
        private Bitmap bmp;
        private float fit = 1f;

        PageView(Context c) {
            super(c);
            setScaleType(ScaleType.MATRIX);
            setBackgroundColor(BACKGROUND);
            pinch = new ScaleGestureDetector(c, new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                @Override
                public boolean onScale(ScaleGestureDetector d) {
                    zoomBy(d.getScaleFactor(), d.getFocusX(), d.getFocusY());
                    return true;
                }
            });
            gestures = new GestureDetector(c, new GestureDetector.SimpleOnGestureListener() {
                @Override
                public boolean onDown(MotionEvent e) {
                    return true;
                }

                @Override
                public boolean onScroll(MotionEvent e1, MotionEvent e2, float dx, float dy) {
                    m.postTranslate(-dx, -dy);
                    clamp();
                    return true;
                }

                @Override
                public boolean onDoubleTap(MotionEvent e) {
                    zoomBy(scale() > fit * 1.2f ? fit / scale() : 2.5f, e.getX(), e.getY());
                    return true;
                }

                @Override
                public boolean onFling(MotionEvent e1, MotionEvent e2, float vx, float vy) {
                    if (scale() > fit * 1.05f || Math.abs(vx) < 1.5f * Math.abs(vy) || Math.abs(vx) < 900) return false;
                    turn(vx < 0 ? 1 : -1);
                    return true;
                }
            });
        }

        void show(Bitmap b) {
            Drawable old = getDrawable();
            Bitmap previous = bmp;
            bmp = b;
            setImageBitmap(b);
            if (previous != null && previous != b && old != null) previous.recycle();
            reset();
        }

        private float scale() {
            float[] v = new float[9];
            m.getValues(v);
            return v[Matrix.MSCALE_X];
        }

        private void reset() {
            if (bmp == null || getWidth() == 0) return;
            fit = (float) getWidth() / bmp.getWidth();
            m.reset();
            m.postScale(fit, fit);
            float h = bmp.getHeight() * fit;
            if (h < getHeight()) m.postTranslate(0, (getHeight() - h) / 2f);
            setImageMatrix(m);
        }

        private void zoomBy(float f, float x, float y) {
            float s = scale(), to = Math.max(fit, Math.min(fit * 5f, s * f));
            m.postScale(to / s, to / s, x, y);
            clamp();
        }

        /** Keeps the page on screen: centred when smaller than the view, edges never pulled inside. */
        private void clamp() {
            if (bmp == null) return;
            RectF r = new RectF(0, 0, bmp.getWidth(), bmp.getHeight());
            m.mapRect(r);
            float dx = 0, dy = 0, w = getWidth(), h = getHeight();
            if (r.width() <= w) dx = (w - r.width()) / 2f - r.left;
            else if (r.left > 0) dx = -r.left;
            else if (r.right < w) dx = w - r.right;
            if (r.height() <= h) dy = (h - r.height()) / 2f - r.top;
            else if (r.top > 0) dy = -r.top;
            else if (r.bottom < h) dy = h - r.bottom;
            m.postTranslate(dx, dy);
            setImageMatrix(m);
        }

        @Override
        protected void onSizeChanged(int w, int h, int ow, int oh) {
            super.onSizeChanged(w, h, ow, oh);
            reset();
        }

        @Override
        @SuppressLint("ClickableViewAccessibility") // pages are turned with the ‹ › buttons too
        public boolean onTouchEvent(MotionEvent e) {
            pinch.onTouchEvent(e);
            if (!pinch.isInProgress()) gestures.onTouchEvent(e);
            return true;
        }
    }
}
