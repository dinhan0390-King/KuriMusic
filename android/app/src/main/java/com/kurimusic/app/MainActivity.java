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
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

public class MainActivity extends BridgeActivity {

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
            this.bridge.setWebViewClient(new RangeAwareWebViewClient(this.bridge));
            if (this.bridge.getWebView() != null) {
                WebSettings settings = this.bridge.getWebView().getSettings();
                settings.setMediaPlaybackRequiresUserGesture(false);
            }
        }

        applyImmersiveFullscreen();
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
     * Proper HTTP Range (206 Partial Content / 416) serving for uncompressed media assets.
     * Capacitor's default WebViewLocalServer returns 206 without skipping bytes on the stream.
     */
    private class RangeAwareWebViewClient extends BridgeWebViewClient {

        private final Bridge appBridge;

        RangeAwareWebViewClient(Bridge bridge) {
            super(bridge);
            this.appBridge = bridge;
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

            String path = uri.getPath();
            if (path == null || !isAllowedMediaPath(path)) {
                return super.shouldInterceptRequest(view, request);
            }

            AssetFileDescriptor afd;
            try {
                afd = getAssets().openFd("public" + path);
            } catch (IOException e) {
                return super.shouldInterceptRequest(view, request);
            }

            long totalLength = afd.getLength();
            if (totalLength < 0) {
                closeQuietly(afd);
                return super.shouldInterceptRequest(view, request);
            }

            String mimeType = resolveMimeType(path);
            Map<String, String> reqHeaders = request.getRequestHeaders();
            String rangeHeader = null;
            if (reqHeaders != null) {
                rangeHeader = reqHeaders.get("Range");
                if (rangeHeader == null) {
                    rangeHeader = reqHeaders.get("range");
                }
            }

            if (rangeHeader == null || rangeHeader.trim().isEmpty()) {
                try {
                    InputStream fullStream = afd.createInputStream();
                    Map<String, String> headers = new HashMap<>();
                    headers.put("Accept-Ranges", "bytes");
                    headers.put("Content-Length", String.valueOf(totalLength));
                    headers.put("Cache-Control", "no-cache");
                    return new WebResourceResponse(mimeType, null, 200, "OK", headers, fullStream);
                } catch (IOException e) {
                    closeQuietly(afd);
                    return super.shouldInterceptRequest(view, request);
                }
            }

            String trimmed = rangeHeader.trim();
            if (!trimmed.toLowerCase(Locale.ROOT).startsWith("bytes=")) {
                closeQuietly(afd);
                return buildRangeNotSatisfiable(totalLength);
            }

            String spec = trimmed.substring(6).trim();
            int commaIdx = spec.indexOf(',');
            if (commaIdx >= 0) {
                spec = spec.substring(0, commaIdx).trim();
            }

            int dashIdx = spec.indexOf('-');
            if (dashIdx < 0) {
                closeQuietly(afd);
                return buildRangeNotSatisfiable(totalLength);
            }

            long start;
            long end;
            try {
                String startPart = spec.substring(0, dashIdx).trim();
                String endPart = spec.substring(dashIdx + 1).trim();
                if (startPart.isEmpty()) {
                    if (endPart.isEmpty()) {
                        closeQuietly(afd);
                        return buildRangeNotSatisfiable(totalLength);
                    }
                    long suffixLen = Long.parseLong(endPart);
                    if (suffixLen <= 0) {
                        closeQuietly(afd);
                        return buildRangeNotSatisfiable(totalLength);
                    }
                    start = Math.max(0, totalLength - suffixLen);
                    end = totalLength - 1;
                } else {
                    start = Long.parseLong(startPart);
                    end = endPart.isEmpty() ? totalLength - 1 : Long.parseLong(endPart);
                }
            } catch (NumberFormatException e) {
                closeQuietly(afd);
                return buildRangeNotSatisfiable(totalLength);
            }

            if (totalLength == 0 || start < 0 || start >= totalLength || start > end) {
                closeQuietly(afd);
                return buildRangeNotSatisfiable(totalLength);
            }

            end = Math.min(end, totalLength - 1);
            long contentLength = end - start + 1;

            InputStream raw = null;
            try {
                raw = afd.createInputStream();
                skipFully(raw, start);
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
                    new BoundedInputStream(raw, contentLength)
                );
            } catch (IOException e) {
                if (raw != null) {
                    closeQuietly(raw);
                } else {
                    closeQuietly(afd);
                }
                return buildRangeNotSatisfiable(totalLength);
            }
        }
    }

    private static boolean isAllowedMediaPath(String path) {
        if (!path.startsWith("/songs/")) {
            return false;
        }
        for (String seg : path.split("/")) {
            if ("..".equals(seg)) {
                return false;
            }
        }
        String lower = path.toLowerCase(Locale.ROOT);
        return lower.endsWith(".mp4")
            || lower.endsWith(".m4a")
            || lower.endsWith(".mp3")
            || lower.endsWith(".webm");
    }

    private static String resolveMimeType(String path) {
        String lower = path.toLowerCase(Locale.ROOT);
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
