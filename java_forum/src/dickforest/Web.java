package dickforest;

import com.sun.net.httpserver.HttpExchange;

import java.io.IOException;
import java.io.OutputStream;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

final class Web {
    private static final DateTimeFormatter TIME_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");

    private Web() {}

    static Map<String, String> form(HttpExchange exchange) throws IOException {
        String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
        Map<String, String> values = new HashMap<>();
        if (body.isBlank()) {
            return values;
        }
        for (String pair : body.split("&")) {
            int index = pair.indexOf('=');
            String key = index >= 0 ? pair.substring(0, index) : pair;
            String value = index >= 0 ? pair.substring(index + 1) : "";
            values.put(decode(key), decode(value));
        }
        return values;
    }

    static Multipart multipart(HttpExchange exchange, Path uploadDir) throws IOException {
        String contentType = exchange.getRequestHeaders().getFirst("Content-Type");
        if (contentType == null || !contentType.contains("multipart/form-data")) {
            return new Multipart(form(exchange), List.of());
        }
        String marker = "boundary=";
        int boundaryIndex = contentType.indexOf(marker);
        if (boundaryIndex < 0) {
            return new Multipart(Map.of(), List.of());
        }
        String boundary = "--" + contentType.substring(boundaryIndex + marker.length()).replace("\"", "");
        byte[] body = exchange.getRequestBody().readAllBytes();
        byte[] boundaryBytes = boundary.getBytes(StandardCharsets.ISO_8859_1);
        Map<String, String> fields = new HashMap<>();
        List<String> imagePaths = new java.util.ArrayList<>();

        int position = 0;
        while (position < body.length) {
            int start = indexOf(body, boundaryBytes, position);
            if (start < 0) {
                break;
            }
            start += boundaryBytes.length;
            if (start + 1 < body.length && body[start] == '-' && body[start + 1] == '-') {
                break;
            }
            if (start + 1 < body.length && body[start] == '\r' && body[start + 1] == '\n') {
                start += 2;
            }
            int headerEnd = indexOf(body, "\r\n\r\n".getBytes(StandardCharsets.ISO_8859_1), start);
            if (headerEnd < 0) {
                break;
            }
            int next = indexOf(body, boundaryBytes, headerEnd + 4);
            if (next < 0) {
                break;
            }
            byte[] headers = Arrays.copyOfRange(body, start, headerEnd);
            int dataEnd = next;
            if (dataEnd >= 2 && body[dataEnd - 2] == '\r' && body[dataEnd - 1] == '\n') {
                dataEnd -= 2;
            }
            byte[] value = Arrays.copyOfRange(body, headerEnd + 4, dataEnd);
            String headerText = new String(headers, StandardCharsets.ISO_8859_1);
            String name = dispositionValue(headerText, "name");
            String filename = dispositionValue(headerText, "filename");
            if (!name.isBlank() && filename.isBlank()) {
                fields.put(name, new String(value, StandardCharsets.UTF_8));
            } else if (!name.isBlank() && !filename.isBlank() && value.length > 0) {
                Path incomingDir = uploadDir.resolve("_incoming");
                Files.createDirectories(incomingDir);
                String extension = extension(filename);
                String storedName = UUID.randomUUID() + extension;
                Path target = incomingDir.resolve(storedName);
                Files.write(target, value);
                imagePaths.add("/uploads/_incoming/" + storedName);
            }
            position = next;
        }
        return new Multipart(fields, imagePaths);
    }

    static String query(HttpExchange exchange, String key) {
        String query = exchange.getRequestURI().getRawQuery();
        if (query == null || query.isBlank()) {
            return "";
        }
        for (String pair : query.split("&")) {
            int index = pair.indexOf('=');
            String itemKey = index >= 0 ? pair.substring(0, index) : pair;
            String value = index >= 0 ? pair.substring(index + 1) : "";
            if (decode(itemKey).equals(key)) {
                return decode(value);
            }
        }
        return "";
    }

    static Map<String, String> cookies(HttpExchange exchange) {
        Map<String, String> cookies = new HashMap<>();
        List<String> headers = exchange.getRequestHeaders().getOrDefault("Cookie", List.of());
        for (String header : headers) {
            for (String part : header.split(";")) {
                int index = part.indexOf('=');
                if (index > 0) {
                    cookies.put(part.substring(0, index).trim(), part.substring(index + 1).trim());
                }
            }
        }
        return cookies;
    }

    static void setCookie(HttpExchange exchange, String name, String value) {
        exchange.getResponseHeaders().add("Set-Cookie", name + "=" + value + "; Path=/; HttpOnly; SameSite=Lax");
    }

    static void clearCookie(HttpExchange exchange, String name) {
        exchange.getResponseHeaders().add("Set-Cookie", name + "=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax");
    }

    static void html(HttpExchange exchange, String html) throws IOException {
        byte[] bytes = html.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "text/html; charset=UTF-8");
        exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        exchange.sendResponseHeaders(200, bytes.length);
        try (OutputStream output = exchange.getResponseBody()) {
            output.write(bytes);
        }
    }

    static void json(HttpExchange exchange, String json) throws IOException {
        byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json; charset=UTF-8");
        exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        exchange.sendResponseHeaders(200, bytes.length);
        try (OutputStream output = exchange.getResponseBody()) {
            output.write(bytes);
        }
    }

    static void file(HttpExchange exchange, Path file) throws IOException {
        if (!Files.exists(file) || !Files.isRegularFile(file)) {
            exchange.sendResponseHeaders(404, -1);
            exchange.close();
            return;
        }
        String name = file.getFileName().toString().toLowerCase();
        String type = name.endsWith(".png") ? "image/png" : name.endsWith(".gif") ? "image/gif" : name.endsWith(".webp") ? "image/webp" : name.endsWith(".txt") ? "text/plain; charset=UTF-8" : "image/jpeg";
        byte[] bytes = Files.readAllBytes(file);
        exchange.getResponseHeaders().set("Content-Type", type);
        exchange.getResponseHeaders().set("Cache-Control", "public, max-age=86400");
        exchange.sendResponseHeaders(200, bytes.length);
        try (OutputStream output = exchange.getResponseBody()) {
            output.write(bytes);
        }
    }

    static void redirect(HttpExchange exchange, String location) throws IOException {
        exchange.getResponseHeaders().set("Location", location);
        exchange.sendResponseHeaders(303, -1);
        exchange.close();
    }

    static String csrf(HttpExchange exchange) {
        Map<String, String> cookies = cookies(exchange);
        String token = cookies.get("csrf");
        if (token == null || token.isBlank()) {
            token = UUID.randomUUID().toString();
            setCookie(exchange, "csrf", token);
        }
        return token;
    }

    static boolean validCsrf(HttpExchange exchange, Map<String, String> form) {
        return cookies(exchange).getOrDefault("csrf", "").equals(form.getOrDefault("csrf", "missing"));
    }

    static String escape(String value) {
        if (value == null) {
            return "";
        }
        return value.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\"", "&quot;")
                .replace("'", "&#39;");
    }

    static String text(String value) {
        return escape(value).replace("\n", "<br>");
    }

    static String time(LocalDateTime value) {
        return value == null ? "" : value.format(TIME_FORMAT);
    }

    static long idFromPath(String path, String prefix) {
        String tail = path.substring(prefix.length());
        int slash = tail.indexOf('/');
        String raw = slash >= 0 ? tail.substring(0, slash) : tail;
        try {
            return Long.parseLong(raw);
        } catch (NumberFormatException error) {
            return -1;
        }
    }

    static Optional<Models.User> currentUser(HttpExchange exchange, ForumStore store) {
        String raw = cookies(exchange).getOrDefault("user_id", "");
        try {
            return store.user(Long.parseLong(raw));
        } catch (NumberFormatException error) {
            return Optional.empty();
        }
    }

    private static String decode(String value) {
        return URLDecoder.decode(value, StandardCharsets.UTF_8);
    }

    private static int indexOf(byte[] source, byte[] target, int from) {
        outer:
        for (int i = Math.max(from, 0); i <= source.length - target.length; i++) {
            for (int j = 0; j < target.length; j++) {
                if (source[i + j] != target[j]) {
                    continue outer;
                }
            }
            return i;
        }
        return -1;
    }

    private static String dispositionValue(String headers, String key) {
        String marker = key + "=\"";
        int start = headers.indexOf(marker);
        if (start < 0) {
            return "";
        }
        start += marker.length();
        int end = headers.indexOf('"', start);
        return end < 0 ? "" : headers.substring(start, end);
    }

    private static String extension(String filename) {
        String lower = filename.toLowerCase();
        if (lower.endsWith(".png")) {
            return ".png";
        }
        if (lower.endsWith(".gif")) {
            return ".gif";
        }
        if (lower.endsWith(".webp")) {
            return ".webp";
        }
        return ".jpg";
    }

    record Multipart(Map<String, String> fields, List<String> imagePaths) {}
}
