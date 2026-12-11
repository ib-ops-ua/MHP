package ua.mhp.traininggame;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.content.res.AssetManager;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

/**
 * The encyclopedia library: PDFs bundled in the APK (assets/law/), shown in the learner's PDF
 * viewer or saved where the learner chooses. No permissions: a viewer gets a one-time read grant
 * for one file through this non-exported provider; saving goes through the system file picker.
 */
public final class LibraryDocs extends ContentProvider {
    static final String AUTHORITY = "ua.mhp.traininggame.library";

    /**
     * A document id is the name of a bundled PDF without ".pdf" (assets/law/<id>.pdf). Only such files
     * can ever be opened or saved; the id may hold only lower-case letters, digits and dashes.
     */
    private static final java.util.regex.Pattern ID = java.util.regex.Pattern.compile("[a-z0-9-]{1,80}");

    static boolean known(Context c, String id) {
        if (id == null || !ID.matcher(id).matches() || c == null) return false;
        try (InputStream in = c.getAssets().open(asset(id))) {
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    private static String asset(String id) {
        return "law/" + id + ".pdf";
    }

    static String fileName(String id) {
        return id + ".pdf";
    }

    /** All bundled PDFs, sorted: the index is the request code offset for saving (stable per APK). */
    static String[] all(Context c) {
        try {
            String[] names = c.getAssets().list("law");
            java.util.List<String> ids = new java.util.ArrayList<>();
            if (names != null) for (String n : names) if (n.endsWith(".pdf")) ids.add(n.substring(0, n.length() - 4));
            java.util.Collections.sort(ids);
            return ids.toArray(new String[0]);
        } catch (IOException e) {
            return new String[0];
        }
    }

    static InputStream open(Context c, String id) throws IOException {
        return c.getAssets().open(asset(id), AssetManager.ACCESS_STREAMING);
    }

    /** Copies the PDF into the cache (assets may be compressed) and returns its content URI. */
    static Uri share(Context c, String id) throws IOException {
        prepare(c, id);
        return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(id).build();
    }

    /** The bundled PDF as a file in the app cache (for the in-app reader and for sharing). */
    static File prepare(Context c, String id) throws IOException {
        if (!known(c, id)) throw new IOException("unknown document");
        File dir = cacheDir(c);
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("no cache dir");
        File f = new File(dir, fileName(id));
        if (!f.isFile() || f.length() == 0) {
            File tmp = new File(dir, fileName(id) + ".part");
            try (InputStream in = open(c, id); OutputStream out = new FileOutputStream(tmp)) {
                copy(in, out);
            }
            if (!tmp.renameTo(f)) throw new IOException("rename failed");
        }
        return f;
    }

    /** One folder per app version, so an updated PDF is never served from an old copy. */
    private static File cacheDir(Context c) {
        return new File(new File(c.getCacheDir(), "library"), String.valueOf(BuildConfig.VERSION_CODE));
    }

    static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] buf = new byte[65536];
        for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
    }

    private File fileFor(Uri uri) throws FileNotFoundException {
        String id = uri.getLastPathSegment();
        if (!known(getContext(), id)) throw new FileNotFoundException("unknown document");
        File f = new File(cacheDir(getContext()), fileName(id));
        if (!f.isFile()) throw new FileNotFoundException("not prepared");
        return f;
    }

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (!"r".equals(mode)) throw new FileNotFoundException("read only");
        return ParcelFileDescriptor.open(fileFor(uri), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public String getType(Uri uri) {
        return known(getContext(), uri.getLastPathSegment()) ? "application/pdf" : null;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] args, String sort) {
        File f;
        try {
            f = fileFor(uri);
        } catch (FileNotFoundException e) {
            return null;
        }
        String[] cols = projection != null ? projection : new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        MatrixCursor c = new MatrixCursor(cols, 1);
        Object[] row = new Object[cols.length];
        for (int i = 0; i < cols.length; i++) {
            if (OpenableColumns.DISPLAY_NAME.equals(cols[i])) row[i] = f.getName();
            else if (OpenableColumns.SIZE.equals(cols[i])) row[i] = f.length();
        }
        c.addRow(row);
        return c;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        throw new UnsupportedOperationException("read only");
    }

    @Override
    public int delete(Uri uri, String selection, String[] args) {
        throw new UnsupportedOperationException("read only");
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] args) {
        throw new UnsupportedOperationException("read only");
    }
}
