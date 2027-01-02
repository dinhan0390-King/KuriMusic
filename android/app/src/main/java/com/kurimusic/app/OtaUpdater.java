package com.kurimusic.app;

import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import com.getcapacitor.Bridge;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Lightweight native Over-The-Air (OTA) updater for KuriMusic web assets,
 * lyrics JSON, and poster images (~5 MB zip). Large bundled HD MP4 videos
 * stay in the APK untouched unless explicitly included in an OTA bundle.
 */
public final class OtaUpdater {

    private static final String VERSION_URL =
        "https://github.com/dinhan0390-King/KuriMusic/releases/download/latest/ota-version.json";
    private static final String BUNDLE_URL =
        "https://github.com/dinhan0390-King/KuriMusic/releases/download/latest/ota-bundle.zip";
    private static final String APK_DOWNLOAD_URL =
        "https://github.com/dinhan0390-King/KuriMusic/releases/download/latest/KuriMusic.apk";
    private static final String ALLOWED_MEDIA_URL_PREFIX =
        "https://github.com/dinhan0390-King/KuriMusic/releases/download/";
    private static final Pattern SAFE_SONG_ID = Pattern.compile("^[a-z0-9-]+$");
    private static final int CONNECT_TIMEOUT_MS = 8000;
    private static final int READ_TIMEOUT_MS = 30000;
    private static final int MEDIA_READ_TIMEOUT_MS = 60000;
    private static final int MAX_REDIRECTS = 5;

    private final Context appContext;
    private final Bridge bridge;
    private final File otaDir;
    private final File otaMediaDir;
    private final File stagingDir;
    private final File oldDir;
    private final File tmpZip;
    private final long apkVersionCode;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final ExecutorService mediaExecutor = Executors.newSingleThreadExecutor();
    private final Set<String> inFlightVideos = Collections.synchronizedSet(new HashSet<>());
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final AtomicBoolean busy = new AtomicBoolean(false);
    private final AtomicBoolean mediaSyncBusy = new AtomicBoolean(false);
    private volatile String otaCanonicalPrefix;
    private volatile String otaMediaCanonicalPrefix;

    public OtaUpdater(Context context, Bridge bridge) {
        this.appContext = context.getApplicationContext();
        this.bridge = bridge;
        File filesDir = appContext.getFilesDir();
        this.otaDir = new File(filesDir, "ota_web");
        this.otaMediaDir = new File(filesDir, "ota_media");
        this.stagingDir = new File(filesDir, "ota_staging");
        this.oldDir = new File(filesDir, "ota_old");
        this.tmpZip = new File(filesDir, "ota_tmp.zip");
        this.apkVersionCode = readApkVersionCode(appContext);

        // Clean leftover temp directories & invalidate stale OTA after a newer APK install
        deleteRecursively(stagingDir);
        deleteRecursively(oldDir);
        if (tmpZip.exists()) {
            //noinspection ResultOfMethodCallIgnored
            tmpZip.delete();
        }
        if (!otaMediaDir.exists()) {
            //noinspection ResultOfMethodCallIgnored
            otaMediaDir.mkdirs();
        }
        validateOrClearExistingOta();
        refreshCanonicalPrefix();
    }

    private void refreshCanonicalPrefix() {
        try {
            String p = otaDir.getCanonicalPath();
            this.otaCanonicalPrefix = p.endsWith(File.separator) ? p : p + File.separator;
        } catch (IOException e) {
            this.otaCanonicalPrefix = null;
        }
        try {
            String mp = otaMediaDir.getCanonicalPath();
            this.otaMediaCanonicalPrefix = mp.endsWith(File.separator) ? mp : mp + File.separator;
        } catch (IOException e) {
            this.otaMediaCanonicalPrefix = null;
        }
    }

    private static long readApkVersionCode(Context ctx) {
        try {
            PackageInfo info = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                return info.getLongVersionCode();
            }
            //noinspection deprecation
            return info.versionCode;
        } catch (Exception e) {
            return 0L;
        }
    }

    private void validateOrClearExistingOta() {
        if (!otaDir.exists()) return;
        File indexFile = new File(otaDir, "index.html");
        File catalogFile = new File(otaDir, "songs/catalog.json");
        File metaFile = new File(otaDir, "ota-meta.json");
        if (!indexFile.isFile() || !catalogFile.isFile() || !metaFile.isFile()) {
            deleteRecursively(otaDir);
            return;
        }
        try {
            JSONObject meta = readJsonFile(metaFile);
            long savedApkCode = meta.optLong("apkVersionCode", 0L);
            if (apkVersionCode > savedApkCode && savedApkCode > 0L) {
                // User installed a newer APK manually; let bundled assets win
                deleteRecursively(otaDir);
            }
        } catch (Exception e) {
            deleteRecursively(otaDir);
        }
    }

    /**
     * Resolve a request path (e.g. "/assets/index.js" or "/songs/catalog.json")
     * to a file inside ota_web if it exists and stays strictly inside ota_web.
     */
    public File resolveOtaFile(String requestPath) {
        if (!otaDir.isDirectory() || otaCanonicalPrefix == null || requestPath == null) {
            return null;
        }
        String clean = requestPath.startsWith("/") ? requestPath.substring(1) : requestPath;
        if (clean.isEmpty() || clean.contains("\\")) {
            return null;
        }
        for (String seg : clean.split("/")) {
            if ("..".equals(seg)) {
                return null;
            }
        }
        File candidate = new File(otaDir, clean);
        if (!candidate.isFile()) {
            return null;
        }
        try {
            String canonical = candidate.getCanonicalPath();
            if (!canonical.startsWith(otaCanonicalPrefix)) {
                return null;
            }
            return candidate;
        } catch (IOException e) {
            return null;
        }
    }

    /**
     * Resolve a cached offline video inside persistent ota_media/ (survives ota_web swaps).
     */
    public File resolveMediaFile(String requestPath) {
        if (!otaMediaDir.isDirectory() || otaMediaCanonicalPrefix == null || requestPath == null) {
            return null;
        }
        String clean = requestPath.startsWith("/") ? requestPath.substring(1) : requestPath;
        if (clean.isEmpty() || clean.contains("\\")) {
            return null;
        }
        for (String seg : clean.split("/")) {
            if ("..".equals(seg)) {
                return null;
            }
        }
        File candidate = new File(otaMediaDir, clean);
        if (!candidate.isFile() || candidate.length() < 102400L) {
            return null;
        }
        try {
            String canonical = candidate.getCanonicalPath();
            if (!canonical.startsWith(otaMediaCanonicalPrefix)) {
                return null;
            }
            return candidate;
        } catch (IOException e) {
            return null;
        }
    }

    public void scheduleStartupCheck() {
        mainHandler.postDelayed(() -> checkForUpdateInternal(false), 2500L);
        mainHandler.postDelayed(() -> syncOfflineVideosInternal(false), 6000L);
    }

    public void shutdown() {
        executor.shutdownNow();
        mediaExecutor.shutdownNow();
    }

    private String readActiveText(String relPath) throws IOException {
        String clean = relPath.startsWith("/") ? relPath.substring(1) : relPath;
        File otaFile = resolveOtaFile("/" + clean);
        if (otaFile != null) {
            try (InputStream in = new FileInputStream(otaFile)) {
                return readStreamToString(in);
            }
        }
        try (InputStream in = appContext.getAssets().open("public/" + clean)) {
            return readStreamToString(in);
        }
    }

    private boolean hasLocalVideo(String songId) {
        if (songId == null || songId.isEmpty()) return false;
        File cached = new File(otaMediaDir, "songs/" + songId + "/video.mp4");
        if (cached.isFile() && cached.length() >= 102400L) {
            return true;
        }
        try (AssetFileDescriptor afd = appContext.getAssets().openFd("public/songs/" + songId + "/video.mp4")) {
            return afd.getLength() >= 102400L;
        } catch (Exception e) {
            return false;
        }
    }

    private void pruneUnusedCachedMedia(Set<String> activeSongIds) {
        File songsRoot = new File(otaMediaDir, "songs");
        if (!songsRoot.isDirectory()) return;
        File[] children = songsRoot.listFiles();
        if (children == null) return;
        for (File child : children) {
            if (child.isDirectory() && !activeSongIds.contains(child.getName())) {
                deleteRecursively(child);
            }
        }
    }

    private boolean downloadVideoFile(String safeId, String remoteUrl) {
        File targetDir = new File(otaMediaDir, "songs/" + safeId);
        File targetFile = new File(targetDir, "video.mp4");
        if (targetFile.isFile() && targetFile.length() >= 102400L) {
            return true;
        }
        if (!inFlightVideos.add(safeId)) {
            return false;
        }
        File tmpFile = new File(targetDir, "video.mp4.tmp");
        HttpURLConnection conn = null;
        try {
            if (!targetDir.exists() && !targetDir.mkdirs()) {
                return false;
            }
            conn = openFollowingRedirects(remoteUrl, MEDIA_READ_TIMEOUT_MS);
            try (InputStream in = conn.getInputStream();
                 FileOutputStream out = new FileOutputStream(tmpFile)) {
                byte[] buf = new byte[32768];
                int n;
                while ((n = in.read(buf)) >= 0) {
                    if (n > 0) out.write(buf, 0, n);
                }
            }
            if (tmpFile.isFile() && tmpFile.length() >= 102400L) {
                if (targetFile.exists()) {
                    //noinspection ResultOfMethodCallIgnored
                    targetFile.delete();
                }
                return tmpFile.renameTo(targetFile);
            }
            if (tmpFile.exists()) {
                //noinspection ResultOfMethodCallIgnored
                tmpFile.delete();
            }
            return false;
        } catch (Exception ignored) {
            if (tmpFile.exists()) {
                //noinspection ResultOfMethodCallIgnored
                tmpFile.delete();
            }
            return false;
        } finally {
            if (conn != null) conn.disconnect();
            inFlightVideos.remove(safeId);
        }
    }

    private static final class PendingVideo {
        final String id;
        final String title;
        final String remoteUrl;

        PendingVideo(String id, String title, String remoteUrl) {
            this.id = id;
            this.title = title;
            this.remoteUrl = remoteUrl;
        }
    }

    @JavascriptInterface
    public void cacheVideo(String songId, String remoteUrl) {
        if (songId == null || remoteUrl == null) return;
        String safeId = songId.trim().toLowerCase(Locale.ROOT);
        if (!SAFE_SONG_ID.matcher(safeId).matches()) return;
        if (!remoteUrl.startsWith(ALLOWED_MEDIA_URL_PREFIX)) return;
        mediaExecutor.execute(() -> downloadVideoFile(safeId, remoteUrl));
    }

    @JavascriptInterface
    public void syncOfflineVideos() {
        syncOfflineVideosInternal(true);
    }

    @JavascriptInterface
    public String getOfflineMediaStatus() {
        int totalCount = 0;
        int cachedCount = 0;
        int missingCount = 0;
        try {
            JSONArray cat = new JSONArray(readActiveText("songs/catalog.json"));
            for (int i = 0; i < cat.length(); i++) {
                String rel = cat.optString(i, "").trim();
                if (rel.isEmpty()) continue;
                try {
                    JSONObject song = new JSONObject(readActiveText(rel));
                    String id = song.optString("id", "").trim().toLowerCase(Locale.ROOT);
                    if (!SAFE_SONG_ID.matcher(id).matches()) continue;
                    totalCount++;
                    if (hasLocalVideo(id)) {
                        cachedCount++;
                    } else {
                        String remoteUrl = song.optString("remoteVideoUrl", "").trim();
                        if (remoteUrl.startsWith(ALLOWED_MEDIA_URL_PREFIX)) {
                            missingCount++;
                        }
                    }
                } catch (Exception ignored) {
                    // Skip unreadable song metadata
                }
            }
        } catch (Exception ignored) {
            // Return default zero counts
        }
        try {
            JSONObject obj = new JSONObject();
            obj.put("supported", true);
            obj.put("syncing", mediaSyncBusy.get());
            obj.put("totalCount", totalCount);
            obj.put("cachedCount", cachedCount);
            obj.put("missingCount", missingCount);
            return obj.toString();
        } catch (Exception e) {
            return "{\"supported\":true,\"syncing\":false,\"totalCount\":0,\"cachedCount\":0,\"missingCount\":0}";
        }
    }

    private void syncOfflineVideosInternal(boolean userInitiated) {
        if (!mediaSyncBusy.compareAndSet(false, true)) {
            return;
        }
        mediaExecutor.execute(() -> {
            try {
                JSONArray cat = new JSONArray(readActiveText("songs/catalog.json"));
                Set<String> activeIds = new HashSet<>();
                List<PendingVideo> missing = new ArrayList<>();
                for (int i = 0; i < cat.length(); i++) {
                    String rel = cat.optString(i, "").trim();
                    if (rel.isEmpty()) continue;
                    try {
                        JSONObject song = new JSONObject(readActiveText(rel));
                        String id = song.optString("id", "").trim().toLowerCase(Locale.ROOT);
                        if (!SAFE_SONG_ID.matcher(id).matches()) continue;
                        activeIds.add(id);
                        if (!hasLocalVideo(id)) {
                            String remoteUrl = song.optString("remoteVideoUrl", "").trim();
                            if (remoteUrl.startsWith(ALLOWED_MEDIA_URL_PREFIX)) {
                                String title = song.optString("title", id);
                                missing.add(new PendingVideo(id, title, remoteUrl));
                            }
                        }
                    } catch (Exception ignored) {
                        // Skip malformed entry
                    }
                }

                pruneUnusedCachedMedia(activeIds);

                if (missing.isEmpty()) {
                    if (userInitiated) {
                        emitMediaSync("done", 0, 0, 0, "", "Tất cả bài hát đã sẵn sàng xem offline!");
                    }
                    return;
                }

                int total = missing.size();
                int completed = 0;
                int failed = 0;
                for (int i = 0; i < total; i++) {
                    PendingVideo item = missing.get(i);
                    emitMediaSync(
                        "syncing",
                        completed,
                        total,
                        total - completed,
                        item.title,
                        "Đang tải về máy xem offline (" + (i + 1) + "/" + total + "): " + item.title
                    );
                    if (downloadVideoFile(item.id, item.remoteUrl)) {
                        completed++;
                    } else {
                        failed++;
                    }
                }

                if (failed == 0) {
                    emitMediaSync(
                        "done",
                        completed,
                        total,
                        0,
                        "",
                        "Đã tải xong " + completed + " bài mới — xem offline 100%!"
                    );
                } else {
                    emitMediaSync(
                        "error",
                        completed,
                        total,
                        failed,
                        "",
                        "Còn " + failed + " bài chưa lưu offline. Bật mạng rồi bấm Tải offline."
                    );
                }
            } catch (Exception e) {
                if (userInitiated) {
                    emitMediaSync("error", 0, 0, 0, "", "Chưa đồng bộ được video offline. Thử lại khi có mạng.");
                }
            } finally {
                mediaSyncBusy.set(false);
            }
        });
    }

    private void emitMediaSync(
        String status,
        int completed,
        int total,
        int missingCount,
        String currentTitle,
        String message
    ) {
        WebView wv = bridge != null ? bridge.getWebView() : null;
        if (wv == null) return;
        try {
            JSONObject detail = new JSONObject();
            detail.put("status", status);
            detail.put("completed", completed);
            detail.put("total", total);
            detail.put("missingCount", missingCount);
            if (!currentTitle.isEmpty()) detail.put("currentTitle", currentTitle);
            if (!message.isEmpty()) detail.put("message", message);
            final String js =
                "window.dispatchEvent(new CustomEvent('kuri-media-sync',{detail:" + detail.toString() + "}));";
            wv.post(() -> wv.evaluateJavascript(js, null));
        } catch (Exception ignored) {
            // Ignore UI dispatch errors
        }
    }

    @JavascriptInterface
    public void checkForUpdate() {
        checkForUpdateInternal(true);
    }

    @JavascriptInterface
    public void applyUpdate() {
        WebView wv = bridge != null ? bridge.getWebView() : null;
        if (wv == null) return;
        final String localUrl = bridge.getLocalUrl();
        wv.post(() -> {
            if (localUrl != null && !localUrl.isEmpty()) {
                wv.loadUrl(localUrl);
            } else {
                wv.reload();
            }
        });
    }

    @JavascriptInterface
    public void openApkDownload() {
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(APK_DOWNLOAD_URL));
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            appContext.startActivity(intent);
        } catch (Exception ignored) {
            emitStatus("error", "", "", "Không mở được trình duyệt để tải APK.");
        }
    }

    @JavascriptInterface
    public String getCurrentInfo() {
        try {
            JSONObject obj = new JSONObject();
            JSONObject localMeta = readActiveMeta();
            obj.put("version", localMeta.optString("version", ""));
            obj.put("commit", localMeta.optString("commit", ""));
            obj.put("otaActive", new File(otaDir, "ota-meta.json").isFile());
            obj.put("apkVersionCode", apkVersionCode);
            return obj.toString();
        } catch (Exception e) {
            return "{}";
        }
    }

    private void checkForUpdateInternal(boolean userInitiated) {
        if (!busy.compareAndSet(false, true)) {
            return;
        }
        executor.execute(() -> {
            try {
                if (userInitiated) {
                    emitStatus("checking", "", "", "Đang kiểm tra bản cập nhật...");
                }

                String versionJsonStr = downloadString(VERSION_URL);
                JSONObject remote = new JSONObject(versionJsonStr);
                String remoteCommit = remote.optString("commit", "").trim();
                String remoteVersion = remote.optString("version", "").trim();
                String expectedSha = remote.optString("zipSha256", "").trim().toLowerCase(Locale.ROOT);
                long minApkCode = remote.optLong("minApkVersionCode", 0L);
                if (minApkCode > apkVersionCode) {
                    emitStatus(
                        "apk-required",
                        remoteVersion,
                        remoteCommit,
                        "Đã có bản " + remoteVersion + " thêm bài hát mới — bấm để tải APK mới."
                    );
                    return;
                }
                if (remoteCommit.isEmpty()) {
                    if (userInitiated) {
                        emitStatus("up-to-date", "", "", "Bạn đang dùng bản mới nhất.");
                    }
                    return;
                }

                JSONObject current = readActiveMeta();
                String currentCommit = current.optString("commit", "").trim();
                if (!currentCommit.isEmpty() && currentCommit.equalsIgnoreCase(remoteCommit)) {
                    if (userInitiated) {
                        emitStatus("up-to-date", remoteVersion, remoteCommit, "App đang ở bản mới nhất.");
                    }
                    return;
                }

                emitStatus("downloading", remoteVersion, remoteCommit, "Đang tải bản cập nhật " + remoteVersion + "...");
                String actualSha = downloadFileWithSha256(BUNDLE_URL, tmpZip);
                if (!expectedSha.isEmpty() && !expectedSha.equalsIgnoreCase(actualSha)) {
                    throw new IOException("SHA-256 mismatch for OTA bundle");
                }

                deleteRecursively(stagingDir);
                if (!stagingDir.mkdirs()) {
                    throw new IOException("Failed to create OTA staging directory");
                }
                unzipSafely(tmpZip, stagingDir);

                if (!new File(stagingDir, "index.html").isFile()
                    || !new File(stagingDir, "songs/catalog.json").isFile()) {
                    throw new IOException("OTA bundle is incomplete");
                }

                JSONObject meta = new JSONObject();
                meta.put("version", remoteVersion);
                meta.put("commit", remoteCommit);
                meta.put("apkVersionCode", apkVersionCode);
                meta.put("zipSha256", actualSha);
                writeStringFile(new File(stagingDir, "ota-meta.json"), meta.toString());

                // Atomic swap: ota_web -> ota_old, ota_staging -> ota_web
                deleteRecursively(oldDir);
                if (otaDir.exists() && !otaDir.renameTo(oldDir)) {
                    throw new IOException("Failed to back up previous OTA directory");
                }
                if (!stagingDir.renameTo(otaDir)) {
                    // Roll back if rename failed
                    if (oldDir.exists()) {
                        //noinspection ResultOfMethodCallIgnored
                        oldDir.renameTo(otaDir);
                    }
                    throw new IOException("Failed to activate new OTA directory");
                }
                deleteRecursively(oldDir);
                refreshCanonicalPrefix();

                emitStatus(
                    "ready",
                    remoteVersion,
                    remoteCommit,
                    "Đã tải xong bản cập nhật " + remoteVersion
                );
                syncOfflineVideosInternal(false);
            } catch (Exception e) {
                if (userInitiated) {
                    emitStatus("error", "", "", "Chưa kiểm tra được cập nhật. Thử lại khi có mạng.");
                }
            } finally {
                deleteRecursively(stagingDir);
                if (tmpZip.exists()) {
                    //noinspection ResultOfMethodCallIgnored
                    tmpZip.delete();
                }
                busy.set(false);
            }
        });
    }

    private JSONObject readActiveMeta() {
        File otaMeta = new File(otaDir, "ota-meta.json");
        if (otaMeta.isFile()) {
            try {
                return readJsonFile(otaMeta);
            } catch (Exception ignored) {
                // Fall through to bundled version
            }
        }
        try (InputStream in = appContext.getAssets().open("public/ota-version.json")) {
            return new JSONObject(readStreamToString(in));
        } catch (Exception ignored) {
            return new JSONObject();
        }
    }

    private void emitStatus(String status, String version, String commit, String message) {
        WebView wv = bridge != null ? bridge.getWebView() : null;
        if (wv == null) return;
        try {
            JSONObject detail = new JSONObject();
            detail.put("status", status);
            if (!version.isEmpty()) detail.put("version", version);
            if (!commit.isEmpty()) detail.put("commit", commit);
            if (!message.isEmpty()) detail.put("message", message);
            final String js =
                "window.dispatchEvent(new CustomEvent('kuri-ota-status',{detail:" + detail.toString() + "}));";
            wv.post(() -> wv.evaluateJavascript(js, null));
        } catch (Exception ignored) {
            // Ignore UI dispatch errors
        }
    }

    private static HttpURLConnection openFollowingRedirects(String urlStr) throws IOException {
        return openFollowingRedirects(urlStr, READ_TIMEOUT_MS);
    }

    private static HttpURLConnection openFollowingRedirects(String urlStr, int readTimeoutMs) throws IOException {
        String current = urlStr;
        for (int i = 0; i < MAX_REDIRECTS; i++) {
            HttpURLConnection conn = (HttpURLConnection) new URL(current).openConnection();
            conn.setInstanceFollowRedirects(false);
            conn.setConnectTimeout(CONNECT_TIMEOUT_MS);
            conn.setReadTimeout(readTimeoutMs);
            conn.setRequestProperty("Cache-Control", "no-cache");
            conn.setRequestProperty("User-Agent", "KuriMusic-Android-OTA");
            int code = conn.getResponseCode();
            if (code == HttpURLConnection.HTTP_MOVED_PERM
                || code == HttpURLConnection.HTTP_MOVED_TEMP
                || code == HttpURLConnection.HTTP_SEE_OTHER
                || code == 307
                || code == 308) {
                String loc = conn.getHeaderField("Location");
                conn.disconnect();
                if (loc == null || loc.isEmpty()) {
                    throw new IOException("Redirect without Location header");
                }
                current = new URL(new URL(current), loc).toString();
                continue;
            }
            if (code < 200 || code >= 300) {
                conn.disconnect();
                throw new IOException("HTTP " + code + " for " + current);
            }
            return conn;
        }
        throw new IOException("Too many redirects for " + urlStr);
    }

    private static String downloadString(String urlStr) throws IOException {
        HttpURLConnection conn = openFollowingRedirects(urlStr);
        try (InputStream in = conn.getInputStream()) {
            return readStreamToString(in);
        } finally {
            conn.disconnect();
        }
    }

    private static String downloadFileWithSha256(String urlStr, File dest) throws Exception {
        HttpURLConnection conn = openFollowingRedirects(urlStr);
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream in = conn.getInputStream();
             FileOutputStream out = new FileOutputStream(dest)) {
            byte[] buf = new byte[16384];
            int n;
            while ((n = in.read(buf)) >= 0) {
                if (n > 0) {
                    md.update(buf, 0, n);
                    out.write(buf, 0, n);
                }
            }
        } finally {
            conn.disconnect();
        }
        byte[] digest = md.digest();
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte b : digest) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }

    private static void unzipSafely(File zipFile, File targetDir) throws IOException {
        String targetRoot = targetDir.getCanonicalPath();
        String prefix = targetRoot.endsWith(File.separator) ? targetRoot : targetRoot + File.separator;
        byte[] buf = new byte[16384];
        try (ZipInputStream zis = new ZipInputStream(new FileInputStream(zipFile))) {
            ZipEntry entry;
            while ((entry = zis.getNextEntry()) != null) {
                File outFile = new File(targetDir, entry.getName());
                String canonical = outFile.getCanonicalPath();
                if (!canonical.startsWith(prefix)) {
                    throw new IOException("Blocked zip slip entry: " + entry.getName());
                }
                if (entry.isDirectory()) {
                    //noinspection ResultOfMethodCallIgnored
                    outFile.mkdirs();
                } else {
                    File parent = outFile.getParentFile();
                    if (parent != null && !parent.exists()) {
                        //noinspection ResultOfMethodCallIgnored
                        parent.mkdirs();
                    }
                    try (FileOutputStream fos = new FileOutputStream(outFile)) {
                        int n;
                        while ((n = zis.read(buf)) >= 0) {
                            if (n > 0) fos.write(buf, 0, n);
                        }
                    }
                }
                zis.closeEntry();
            }
        }
    }

    private static JSONObject readJsonFile(File f) throws Exception {
        try (InputStream in = new FileInputStream(f)) {
            return new JSONObject(readStreamToString(in));
        }
    }

    private static String readStreamToString(InputStream in) throws IOException {
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        byte[] buf = new byte[4096];
        int n;
        while ((n = in.read(buf)) >= 0) {
            if (n > 0) baos.write(buf, 0, n);
        }
        return baos.toString(StandardCharsets.UTF_8.name());
    }

    private static void writeStringFile(File f, String content) throws IOException {
        try (FileOutputStream fos = new FileOutputStream(f)) {
            fos.write(content.getBytes(StandardCharsets.UTF_8));
        }
    }

    private static void deleteRecursively(File f) {
        if (f == null || !f.exists()) return;
        if (f.isDirectory()) {
            File[] children = f.listFiles();
            if (children != null) {
                for (File child : children) {
                    deleteRecursively(child);
                }
            }
        }
        //noinspection ResultOfMethodCallIgnored
        f.delete();
    }
}
