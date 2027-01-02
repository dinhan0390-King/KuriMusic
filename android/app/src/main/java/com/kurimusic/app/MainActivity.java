package com.kurimusic.app;

import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import androidx.activity.EdgeToEdge;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import com.getcapacitor.Bridge;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

public class MainActivity extends BridgeActivity {

    private OtaUpdater otaUpdater;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode =
                WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }

        if (this.bridge != null) {
            this.otaUpdater = new OtaUpdater(this, this.bridge);
            this.bridge.setWebViewClient(new RangeAwareWebViewClient(this.bridge, this.otaUpdater));
            if (this.bridge.getWebView() != null) {
                WebSettings settings = this.bridge.getWebView().getSettings();
                settings.setMediaPlaybackRequiresUserGesture(false);
                this.bridge.getWebView().addJavascriptInterface(this.otaUpdater, "KuriOta");
            }
            this.otaUpdater.scheduleStartupCheck();
        }

        applyImmersiveFullscreen();
    }

    @Override
    public void onDestroy() {
        if (this.otaUpdater != null) {
            this.otaUpdater.shutdown();
            this.otaUpdater = null;
        }
        super.onDestroy();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) {
            applyImmersiveFullscreen();
        }
    }

    private void applyImmersiveFullscreen() {
        WindowInsetsControllerCompat controller =
            WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
        if (controller != null) {
            controller.setSystemBarsBehavior(
                WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            );
            controller.hide(WindowInsetsCompat.Type.systemBars());
        }
    }

    /**
     * Thread-safe hybrid OTA + APK asset server with proper HTTP Range
     * (206 Partial Content / 416) serving for media files.
     */
    private class RangeAwareWebViewClient extends BridgeWebViewClient {

        private final Bridge appBridge;
        private final OtaUpdater updater;

        RangeAwareWebViewClient(Bridge bridge, OtaUpdater updater) {
            super(bridge);
            this.appBridge = bridge;
            this.updater = updater;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            if (request == null || !"GET".equalsIgnoreCase(request.getMethod())) {
                return super.shouldInterceptRequest(view, request);
            }

            Uri uri = request.getUrl();
            String bridgeHost = appBridge.getHost();
            String reqHost = uri != null ? uri.getHost() : null;
            if (bridgeHost == null || reqHost == null || !reqHost.equalsIgnoreCase(bridgeHost)) {
                return super.shouldInterceptRequest(view, request);
            }

            String rawPath = uri.getPath();
            if (rawPath == null || rawPath.isEmpty()) {
                return super.shouldInterceptRequest(view, request);
            }

            if (isAllowedMediaPath(rawPath)) {
                File cachedMedia = updater != null ? updater.resolveMediaFile(rawPath) : null;
                if (cachedMedia != null) {
                    return serveFileWithRange(cachedMedia, resolveMimeType(rawPath), request);
                }
                File otaMedia = updater != null ? updater.resolveOtaFile(rawPath) : null;
                if (otaMedia != null) {
                    return serveFileWithRange(otaMedia, resolveMimeType(rawPath), request);
                }
                AssetFileDescriptor afd;
                try {
                    afd = getAssets().openFd("public" + rawPath);
                } catch (IOException e) {
                    return super.shouldInterceptRequest(view, request);
                }
                return serveAssetWithRange(afd, resolveMimeType(rawPath), request, view);
            }

            // Serve updated non-media files from ota_web/ when present
            if (updater != null && !hasUnsafeSegment(rawPath)) {
                String lookupPath = rawPath;
                String lastSeg = uri.getLastPathSegment();
                if ("/".equals(rawPath) || (lastSeg != null && !lastSeg.contains("."))) {
                    lookupPath = "/index.html";
                }
                File otaFile = updater.resolveOtaFile(lookupPath);
                if (otaFile != null) {
                    try {
                        InputStream stream = new FileInputStream(otaFile);
                        if ("/index.html".equals(lookupPath)) {
                            stream = appBridge.getLocalServer().getJavaScriptInjectedStream(stream);
                        }
                        Map<String, String> headers = new HashMap<>();
                        headers.put("Cache-Control", "no-cache");
                        return new WebResourceResponse(
                            resolveMimeType(lookupPath),
                            null,
                            200,
                            "OK",
                            headers,
                            stream
                        );
                    } catch (IOException e) {
                        // Fall back to bundled asset
                    }
                }
            }

            return super.shouldInterceptRequest(view, request);
        }

        private WebResourceResponse serveFileWithRange(
            File file,
            String mimeType,
            WebResourceRequest request
        ) {
            long totalLength = file.length();
            if (totalLength < 0) {
                return buildRangeNotSatisfiable(0);
            }
            return serveStreamWithRange(
                () -> new FileInputStream(file),
                null,
                0L,
                totalLength,
                mimeType,
                request
            );
        }

        private WebResourceResponse serveAssetWithRange(
            AssetFileDescriptor afd,
            String mimeType,
            WebResourceRequest request,
            WebView view
        ) {
            long totalLength = afd.getLength();
            long startOffset = afd.getStartOffset();
            if (totalLength < 0 || startOffset < 0) {
                closeQuietly(afd);
                return super.shouldInterceptRequest(view, request);
            }
            return serveStreamWithRange(
                afd::createInputStream,
                afd,
                startOffset,
                totalLength,
                mimeType,
                request
            );
        }

        private WebResourceResponse serveStreamWithRange(
            StreamOpener opener,
            AutoCloseable fallbackCloseable,
            long baseOffset,
            long totalLength,
            String mimeType,
            WebResourceRequest request
        ) {
            Map<String, String> reqHeaders = request.getRequestHeaders();
            String rangeHeader = null;
            if (reqHeaders != null) {
                rangeHeader = reqHeaders.get("Range");
                if (rangeHeader == null) {
                    rangeHeader = reqHeaders.get("range");
                }
            }

            if (rangeHeader == null || rangeHeader.trim().isEmpty()) {
                InputStream raw = null;
                try {
                    raw = opener.open();
                    InputStream body = (raw instanceof FileInputStream)
                        ? new PreadInputStream((FileInputStream) raw, baseOffset, totalLength)
                        : new BoundedInputStream(raw, totalLength);
                    Map<String, String> headers = new HashMap<>();
                    headers.put("Accept-Ranges", "bytes");
                    headers.put("Content-Length", String.valueOf(totalLength));
                    headers.put("Cache-Control", "no-cache");
                    return new WebResourceResponse(mimeType, null, 200, "OK", headers, body);
                } catch (IOException e) {
                    if (raw != null) {
                        closeQuietly(raw);
                    } else {
                        closeQuietly(fallbackCloseable);
                    }
                    return buildRangeNotSatisfiable(totalLength);
                }
            }

            String trimmed = rangeHeader.trim();
            if (!trimmed.toLowerCase(Locale.ROOT).startsWith("bytes=")) {
                closeQuietly(fallbackCloseable);
                return buildRangeNotSatisfiable(totalLength);
            }

            String spec = trimmed.substring(6).trim();
            int commaIdx = spec.indexOf(',');
            if (commaIdx >= 0) {
                spec = spec.substring(0, commaIdx).trim();
            }

            int dashIdx = spec.indexOf('-');
            if (dashIdx < 0) {
                closeQuietly(fallbackCloseable);
                return buildRangeNotSatisfiable(totalLength);
            }

            long start;
            long end;
            try {
                String startPart = spec.substring(0, dashIdx).trim();
                String endPart = spec.substring(dashIdx + 1).trim();
                if (startPart.isEmpty()) {
                    if (endPart.isEmpty()) {
                        closeQuietly(fallbackCloseable);
                        return buildRangeNotSatisfiable(totalLength);
                    }
                    long suffixLen = Long.parseLong(endPart);
                    if (suffixLen <= 0) {
                        closeQuietly(fallbackCloseable);
                        return buildRangeNotSatisfiable(totalLength);
                    }
                    start = Math.max(0, totalLength - suffixLen);
                    end = totalLength - 1;
                } else {
                    start = Long.parseLong(startPart);
                    end = endPart.isEmpty() ? totalLength - 1 : Long.parseLong(endPart);
                }
            } catch (NumberFormatException e) {
                closeQuietly(fallbackCloseable);
                return buildRangeNotSatisfiable(totalLength);
            }

            if (totalLength == 0 || start < 0 || start >= totalLength || start > end) {
                closeQuietly(fallbackCloseable);
                return buildRangeNotSatisfiable(totalLength);
            }

            end = Math.min(end, totalLength - 1);
            long contentLength = end - start + 1;

            InputStream raw = null;
            try {
                raw = opener.open();
                InputStream body;
                if (raw instanceof FileInputStream) {
                    // Use stateless POSIX pread64 via FileChannel.read(buf, absPos) so concurrent
                    // Range requests against base.apk never collide on a shared kernel FD offset!
                    body = new PreadInputStream((FileInputStream) raw, baseOffset + start, contentLength);
                } else {
                    skipFully(raw, start);
                    body = new BoundedInputStream(raw, contentLength);
                }
                Map<String, String> headers = new HashMap<>();
                headers.put("Accept-Ranges", "bytes");
                headers.put("Content-Range", "bytes " + start + "-" + end + "/" + totalLength);
                headers.put("Content-Length", String.valueOf(contentLength));
                headers.put("Cache-Control", "no-cache");
                return new WebResourceResponse(
                    mimeType,
                    null,
                    206,
                    "Partial Content",
                    headers,
                    body
                );
            } catch (IOException e) {
                if (raw != null) {
                    closeQuietly(raw);
                } else {
                    closeQuietly(fallbackCloseable);
                }
                return buildRangeNotSatisfiable(totalLength);
            }
        }
    }

    @FunctionalInterface
    private interface StreamOpener {
        InputStream open() throws IOException;
    }

    private static boolean hasUnsafeSegment(String path) {
        if (path.contains("\\")) return true;
        for (String seg : path.split("/")) {
            if ("..".equals(seg)) return true;
        }
        return false;
    }

    private static boolean isAllowedMediaPath(String path) {
        if (!path.startsWith("/songs/") || hasUnsafeSegment(path)) {
            return false;
        }
        String lower = path.toLowerCase(Locale.ROOT);
        return lower.endsWith(".mp4")
            || lower.endsWith(".m4a")
            || lower.endsWith(".mp3")
            || lower.endsWith(".webm");
    }

    private static String resolveMimeType(String path) {
        String lower = path.toLowerCase(Locale.ROOT);
        if (lower.endsWith(".html")) return "text/html";
        if (lower.endsWith(".js") || lower.endsWith(".mjs")) return "application/javascript";
        if (lower.endsWith(".css")) return "text/css";
        if (lower.endsWith(".json")) return "application/json";
        if (lower.endsWith(".webmanifest")) return "application/manifest+json";
        if (lower.endsWith(".jpg") || lower.endsWith(".jpeg")) return "image/jpeg";
        if (lower.endsWith(".png")) return "image/png";
        if (lower.endsWith(".svg")) return "image/svg+xml";
        if (lower.endsWith(".woff2")) return "font/woff2";
        if (lower.endsWith(".mp4")) return "video/mp4";
        if (lower.endsWith(".m4a")) return "audio/mp4";
        if (lower.endsWith(".mp3")) return "audio/mpeg";
        if (lower.endsWith(".webm")) return "video/webm";
        return "application/octet-stream";
    }

    private static WebResourceResponse buildRangeNotSatisfiable(long totalLength) {
        Map<String, String> headers = new HashMap<>();
        headers.put("Accept-Ranges", "bytes");
        headers.put("Content-Range", "bytes */" + totalLength);
        headers.put("Cache-Control", "no-cache");
        return new WebResourceResponse(
            "text/plain",
            "UTF-8",
            416,
            "Range Not Satisfiable",
            headers,
            new ByteArrayInputStream(new byte[0])
        );
    }

    private static void skipFully(InputStream in, long bytesToSkip) throws IOException {
        long remaining = bytesToSkip;
        byte[] skipBuf = null;
        while (remaining > 0) {
            long skipped = in.skip(remaining);
            if (skipped > 0) {
                remaining -= skipped;
            } else {
                if (skipBuf == null) {
                    skipBuf = new byte[8192];
                }
                int read = in.read(skipBuf, 0, (int) Math.min(remaining, skipBuf.length));
                if (read < 0) {
                    throw new IOException("Unexpected EOF while skipping bytes");
                }
                remaining -= read;
            }
        }
    }

    private static void closeQuietly(AutoCloseable closeable) {
        if (closeable == null) return;
        try {
            closeable.close();
        } catch (Exception ignored) {
            // Ignore close errors
        }
    }

    /**
     * Stateless InputStream backed by FileChannel.read(ByteBuffer, position) (POSIX pread64).
     * Immune to shared kernel file-descriptor offset collisions across concurrent WebView
     * Range requests into the APK archive.
     */
    private static final class PreadInputStream extends InputStream {

        private final FileInputStream owner;
        private final FileChannel channel;
        private long position;
        private long remaining;
        private boolean closed = false;
        private final byte[] singleByte = new byte[1];

        PreadInputStream(FileInputStream owner, long absoluteStart, long length) {
            this.owner = owner;
            this.channel = owner.getChannel();
            this.position = absoluteStart;
            this.remaining = Math.max(0L, length);
        }

        @Override
        public int read() throws IOException {
            int n = read(singleByte, 0, 1);
            return n == 1 ? (singleByte[0] & 0xFF) : -1;
        }

        @Override
        public int read(byte[] b, int off, int len) throws IOException {
            if (len == 0) return 0;
            if (closed || remaining <= 0L) return -1;
            int toRead = (int) Math.min(len, remaining);
            ByteBuffer buf = ByteBuffer.wrap(b, off, toRead);
            int read = 0;
            while (read == 0) {
                read = channel.read(buf, position);
                if (read < 0) {
                    remaining = 0L;
                    return -1;
                }
            }
            position += read;
            remaining -= read;
            return read;
        }

        @Override
        public long skip(long n) {
            if (closed || n <= 0L || remaining <= 0L) return 0L;
            long toSkip = Math.min(n, remaining);
            position += toSkip;
            remaining -= toSkip;
            return toSkip;
        }

        @Override
        public int available() {
            if (closed || remaining <= 0L) return 0;
            return (int) Math.min(remaining, Integer.MAX_VALUE);
        }

        @Override
        public synchronized void close() throws IOException {
            if (!closed) {
                closed = true;
                owner.close();
            }
        }
    }

    private static final class BoundedInputStream extends InputStream {

        private final InputStream delegate;
        private long remaining;

        BoundedInputStream(InputStream delegate, long length) {
            this.delegate = delegate;
            this.remaining = length;
        }

        @Override
        public int read() throws IOException {
            if (remaining <= 0) return -1;
            int b = delegate.read();
            if (b >= 0) remaining--;
            return b;
        }

        @Override
        public int read(byte[] b, int off, int len) throws IOException {
            if (len == 0) return 0;
            if (remaining <= 0) return -1;
            int toRead = (int) Math.min(len, remaining);
            int read = delegate.read(b, off, toRead);
            if (read > 0) remaining -= read;
            return read;
        }

        @Override
        public long skip(long n) throws IOException {
            if (n <= 0 || remaining <= 0) return 0;
            long skipped = delegate.skip(Math.min(n, remaining));
            if (skipped > 0) remaining -= skipped;
            return skipped;
        }

        @Override
        public int available() throws IOException {
            if (remaining <= 0) return 0;
            int avail = delegate.available();
            long capped = Math.min(remaining, Integer.MAX_VALUE);
            return avail > 0 ? (int) Math.min(avail, capped) : (int) capped;
        }

        @Override
        public void close() throws IOException {
            delegate.close();
        }
    }
}
