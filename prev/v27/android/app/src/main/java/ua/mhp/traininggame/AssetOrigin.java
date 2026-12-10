package ua.mhp.traininggame;

import android.content.res.AssetManager;
import android.net.Uri;
import android.webkit.WebResourceResponse;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Serves the bundled web app from a private HTTPS origin instead of {@code file://}.
 *
 * <p>{@code https://appassets.androidplatform.net/} is the host reserved by Android for
 * in-app content (the same one AndroidX WebViewAssetLoader uses), so it never reaches the
 * network. Pages get a normal secure origin, file access can stay disabled, and every
 * other URL is answered locally with 403, so the app cannot load anything from the internet.
 */
final class AssetOrigin {
    static final String HOST = "appassets.androidplatform.net";
    static final String ORIGIN = "https://" + HOST + "/";

    private static final Map<String, String> MIME = new HashMap<>();
    static {
        MIME.put("html", "text/html");
        MIME.put("js", "text/javascript");
        MIME.put("mjs", "text/javascript");
        MIME.put("css", "text/css");
        MIME.put("json", "application/json");
        MIME.put("svg", "image/svg+xml");
        MIME.put("webp", "image/webp");
        MIME.put("png", "image/png");
        MIME.put("jpg", "image/jpeg");
        MIME.put("jpeg", "image/jpeg");
        MIME.put("woff2", "font/woff2");
        MIME.put("mp3", "audio/mpeg");
        MIME.put("ogg", "audio/ogg");
        MIME.put("pdf", "application/pdf");
    }

    /**
     * Defence in depth for bundled pages: nothing may be loaded from outside the app origin and
     * no form or plugin can send data anywhere. Inline code is allowed because the web app and
     * the games are single-file pages; srcdoc game frames inherit this policy.
     */
    static final String CSP = "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            + "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; "
            + "font-src 'self' data:; connect-src 'self'; worker-src 'self' blob:; frame-src 'self' about:; "
            + "object-src 'none'; base-uri 'none'; form-action 'none'";

    private final AssetManager assets;

    AssetOrigin(AssetManager assets) {
        this.assets = assets;
    }

    static boolean isOwn(Uri uri) {
        return uri != null && "https".equals(uri.getScheme()) && HOST.equals(uri.getHost())
                && uri.getPort() == -1;
    }

    /** Never returns null: requests outside the app origin are refused locally. */
    WebResourceResponse handle(Uri uri) {
        if (!isOwn(uri)) return status(403, "Forbidden");
        String path = uri.getPath();
        if (path == null || path.isEmpty() || "/".equals(path)) path = "/index.html";
        path = path.substring(1);
        if (path.contains("..") || path.contains("\\") || path.startsWith("/")) return status(404, "Not Found");
        try {
            InputStream in = assets.open(path, AssetManager.ACCESS_STREAMING);
            String mime = mimeOf(path);
            boolean text = mime.startsWith("text/") || mime.endsWith("json") || mime.endsWith("+xml");
            WebResourceResponse r = new WebResourceResponse(mime, text ? "utf-8" : null, in);
            Map<String, String> headers = new HashMap<>();
            headers.put("X-Content-Type-Options", "nosniff");
            headers.put("Cache-Control", "no-cache");
            if (mime.equals("text/html")) headers.put("Content-Security-Policy", CSP);
            r.setResponseHeaders(headers);
            return r;
        } catch (IOException e) {
            return status(404, "Not Found");
        }
    }

    private static String mimeOf(String path) {
        int dot = path.lastIndexOf('.');
        String ext = dot < 0 ? "" : path.substring(dot + 1).toLowerCase(Locale.ROOT);
        String mime = MIME.get(ext);
        return mime != null ? mime : "application/octet-stream";
    }

    private static WebResourceResponse status(int code, String reason) {
        return new WebResourceResponse("text/plain", "utf-8", code, reason, new HashMap<>(),
                new ByteArrayInputStream(new byte[0]));
    }
}
