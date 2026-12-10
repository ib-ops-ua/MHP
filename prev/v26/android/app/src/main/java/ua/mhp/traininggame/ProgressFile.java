package ua.mhp.traininggame;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.AtomicFile;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/**
 * Durable storage for one UTF-8 text document.
 *
 * <p>Writes go through {@link AtomicFile}: the new content is written to a temporary file,
 * flushed to disk and renamed, so a crash or power loss leaves either the old or the new
 * document, never a torn one.
 *
 * <p>Only the learner-progress instance ({@code legacyPrefsFallback = true}) knows about the
 * 0.6.x storage: until its first successful write it falls back to the SharedPreferences value
 * written by 0.5.3–0.6.4 and removes that value afterwards. Other instances never touch it.
 *
 * <p>The last good document is cached in memory, because the web layer reads its progress
 * several times per save. All instances share one lock, so two activity instances cannot
 * interleave writes. Methods are called from WebView background threads.
 */
final class ProgressFile {
    /** Largest accepted document, in UTF-16 chars. */
    static final int MAX_CHARS = 2_000_000;

    private static final Object LOCK = new Object();
    private static final String LEGACY_PREFS = "mhp_game_local_progress";
    private static final String LEGACY_KEY = "state";

    private final AtomicFile file;
    private final SharedPreferences legacy; // null unless this instance owns the 0.6.x fallback
    private final int maxChars;
    private String cache; // null = not loaded yet

    ProgressFile(Context context, String fileName, boolean legacyPrefsFallback, int maxChars) {
        this.file = new AtomicFile(new File(context.getFilesDir(), fileName));
        this.legacy = legacyPrefsFallback
                ? context.getSharedPreferences(LEGACY_PREFS, Context.MODE_PRIVATE) : null;
        this.maxChars = maxChars;
    }

    /** True when 0.6.x left progress in SharedPreferences that has not been migrated yet. */
    static boolean hasLegacyPrefs(Context context) {
        return context.getSharedPreferences(LEGACY_PREFS, Context.MODE_PRIVATE).contains(LEGACY_KEY);
    }

    /**
     * Returns the stored document, or "" when nothing has been saved yet.
     *
     * @throws IllegalStateException when the file exists but cannot be read. The web layer must
     *     treat this as "storage unavailable", never as "empty", so it does not overwrite a
     *     learner's progress with defaults.
     */
    String read() {
        synchronized (LOCK) {
            if (cache != null) return cache;
            String value;
            try {
                value = new String(file.readFully(), StandardCharsets.UTF_8);
            } catch (FileNotFoundException missing) {
                if (file.getBaseFile().exists()) {
                    throw new IllegalStateException("progress storage exists but cannot be opened", missing);
                }
                value = legacy != null ? legacy.getString(LEGACY_KEY, "") : "";
            } catch (IOException e) {
                throw new IllegalStateException("progress storage unreadable", e);
            }
            cache = value;
            return value;
        }
    }

    /** Atomically replaces the document. Returns false when the data was rejected or not written. */
    boolean write(String data) {
        if (data == null || data.isEmpty() || data.length() > maxChars) return false;
        synchronized (LOCK) {
            FileOutputStream out = null;
            try {
                out = file.startWrite();
                out.write(data.getBytes(StandardCharsets.UTF_8));
                file.finishWrite(out); // fsync + rename
            } catch (IOException e) {
                if (out != null) file.failWrite(out);
                cache = null; // re-read from disk next time
                return false;
            }
            cache = data;
            if (legacy != null && legacy.contains(LEGACY_KEY)) legacy.edit().remove(LEGACY_KEY).commit();
            return true;
        }
    }

    /** Removes the document. */
    void delete() {
        synchronized (LOCK) {
            file.delete();
            cache = "";
        }
    }
}
