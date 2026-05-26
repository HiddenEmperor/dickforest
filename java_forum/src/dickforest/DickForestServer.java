package dickforest;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.file.Path;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.Executors;

public final class DickForestServer {
    private final String accessKey;
    private final Path uploadDir = Path.of("uploads");
    private final ForumStore store;
    private final Renderer renderer;

    private DickForestServer(String accessKey) {
        this.accessKey = accessKey;
        this.store = new ForumStore(Path.of("data", "forum.ser"));
        this.store.organizeUploads(uploadDir);
        this.renderer = new Renderer(store);
    }

    public static void main(String[] args) throws IOException {
        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "8088"));
        String host = System.getenv().getOrDefault("HOST", "0.0.0.0");
        String accessKey = System.getenv().getOrDefault("ACCESS_KEY", "localpass123");
        DickForestServer app = new DickForestServer(accessKey);

        HttpServer server = HttpServer.create(new InetSocketAddress(host, port), 0);
        server.createContext("/", app::handle);
        server.setExecutor(Executors.newFixedThreadPool(12));
        server.start();
        System.out.printf("Treehole Echo Java forum running at http://%s:%d%n", host, port);
    }

    private void handle(HttpExchange exchange) throws IOException {
        try {
            route(exchange);
        } catch (Exception error) {
            error.printStackTrace();
            Web.html(exchange, renderer.gate("服务器处理请求时发生错误：" + error.getMessage()));
        }
    }

    private void route(HttpExchange exchange) throws IOException {
        String method = exchange.getRequestMethod();
        String path = exchange.getRequestURI().getPath();

        if (path.equals("/gate")) {
            if (method.equals("POST")) {
                postGate(exchange);
            } else {
                Web.html(exchange, renderer.gate(Web.query(exchange, "error")));
            }
            return;
        }

        if (path.equals("/logout")) {
            Web.clearCookie(exchange, "gate_ok");
            Web.clearCookie(exchange, "user_id");
            Web.redirect(exchange, "/gate");
            return;
        }

        if (path.startsWith("/uploads/") && method.equals("GET")) {
            String relative = path.substring("/uploads/".length());
            Path target = uploadDir.resolve(relative).normalize();
            if (!target.startsWith(uploadDir.toAbsolutePath().normalize()) && !target.startsWith(uploadDir.normalize())) {
                exchange.sendResponseHeaders(404, -1);
                exchange.close();
            } else {
                Web.file(exchange, target);
            }
            return;
        }

        if (!hasGate(exchange)) {
            Web.redirect(exchange, "/gate");
            return;
        }

        if (path.equals("/login")) {
            if (method.equals("POST")) {
                postLogin(exchange);
            } else {
                Web.html(exchange, renderer.login(Web.csrf(exchange), Web.query(exchange, "error")));
            }
            return;
        }

        if (path.equals("/register")) {
            if (method.equals("POST")) {
                postRegister(exchange);
            } else {
                Web.html(exchange, renderer.register(Web.csrf(exchange), Web.query(exchange, "error")));
            }
            return;
        }

        Optional<Models.User> currentUser = Web.currentUser(exchange, store);
        if (currentUser.isEmpty()) {
            Web.redirect(exchange, "/login");
            return;
        }

        if (path.equals("/") && method.equals("GET")) {
            Web.html(exchange, renderer.forum(
                    currentUser.get(),
                    Web.csrf(exchange),
                    Web.query(exchange, "category"),
                    Web.query(exchange, "notice"),
                    Web.query(exchange, "error")
            ));
            return;
        }

        if (path.equals("/posts") && method.equals("POST")) {
            postCreatePost(exchange, currentUser.get());
            return;
        }

        if (path.startsWith("/posts/") && path.endsWith("/comments") && method.equals("POST")) {
            long postId = Web.idFromPath(path, "/posts/");
            postCreateComment(exchange, currentUser.get(), postId);
            return;
        }

        if (path.startsWith("/posts/") && path.endsWith("/vote") && method.equals("POST")) {
            long postId = Web.idFromPath(path, "/posts/");
            postVote(exchange, currentUser.get(), postId);
            return;
        }

        if (path.startsWith("/comments/") && path.endsWith("/vote") && method.equals("POST")) {
            long commentId = Web.idFromPath(path, "/comments/");
            commentVote(exchange, currentUser.get(), commentId);
            return;
        }

        if (path.startsWith("/posts/") && method.equals("GET")) {
            long postId = Web.idFromPath(path, "/posts/");
            Optional<Models.Post> post = store.post(postId);
            if (post.isPresent()) {
                Web.html(exchange, renderer.post(
                        currentUser.get(),
                        post.get(),
                        Web.csrf(exchange),
                        Web.query(exchange, "notice"),
                        Web.query(exchange, "error")
                ));
            } else {
                Web.redirect(exchange, "/?error=" + url("帖子不存在"));
            }
            return;
        }

        Web.redirect(exchange, "/");
    }

    private void postGate(HttpExchange exchange) throws IOException {
        Map<String, String> form = Web.form(exchange);
        if (accessKey.equals(form.getOrDefault("access_key", ""))) {
            Web.setCookie(exchange, "gate_ok", ForumStore.sha256(accessKey));
            Web.redirect(exchange, "/login");
        } else {
            Web.redirect(exchange, "/gate?error=" + url("访问密钥错误"));
        }
    }

    private void postLogin(HttpExchange exchange) throws IOException {
        Map<String, String> form = Web.form(exchange);
        if (!Web.validCsrf(exchange, form)) {
            Web.redirect(exchange, "/login?error=" + url("表单已过期"));
            return;
        }
        Optional<Models.User> user = store.login(form.getOrDefault("username", ""), form.getOrDefault("password", ""));
        if (user.isPresent()) {
            Web.setCookie(exchange, "user_id", String.valueOf(user.get().id));
            Web.redirect(exchange, "/");
        } else {
            Web.redirect(exchange, "/login?error=" + url("用户名或密码错误"));
        }
    }

    private void postRegister(HttpExchange exchange) throws IOException {
        Map<String, String> form = Web.form(exchange);
        if (!Web.validCsrf(exchange, form)) {
            Web.redirect(exchange, "/register?error=" + url("表单已过期"));
            return;
        }
        try {
            Models.User user = store.register(
                    form.getOrDefault("username", ""),
                    form.getOrDefault("nickname", ""),
                    form.getOrDefault("password", "")
            );
            Web.setCookie(exchange, "user_id", String.valueOf(user.id));
            Web.redirect(exchange, "/");
        } catch (IllegalArgumentException error) {
            Web.redirect(exchange, "/register?error=" + url(error.getMessage()));
        }
    }

    private void postCreatePost(HttpExchange exchange, Models.User user) throws IOException {
        Web.Multipart multipart = Web.multipart(exchange, uploadDir);
        Map<String, String> form = multipart.fields();
        if (!Web.validCsrf(exchange, form)) {
            Web.redirect(exchange, "/?error=" + url("表单已过期"));
            return;
        }
        try {
            Models.Post post = store.createPost(
                    user.id,
                    form.getOrDefault("title", ""),
                    form.getOrDefault("body", ""),
                    form.getOrDefault("category", "general"),
                    multipart.imagePaths()
            );
            store.organizeUploads(uploadDir);
            Web.redirect(exchange, "/posts/" + post.id + "?notice=" + url("主题已发布"));
        } catch (IllegalArgumentException error) {
            Web.redirect(exchange, "/?error=" + url(error.getMessage()));
        }
    }

    private void postCreateComment(HttpExchange exchange, Models.User user, long postId) throws IOException {
        Web.Multipart multipart = Web.multipart(exchange, uploadDir);
        Map<String, String> form = multipart.fields();
        if (!Web.validCsrf(exchange, form)) {
            Web.redirect(exchange, "/posts/" + postId + "?error=" + url("表单已过期"));
            return;
        }
        try {
            store.createComment(postId, user.id, form.getOrDefault("body", ""), multipart.imagePaths());
            store.organizeUploads(uploadDir);
            Web.redirect(exchange, "/posts/" + postId + "?notice=" + url("回复已发布"));
        } catch (IllegalArgumentException error) {
            Web.redirect(exchange, "/posts/" + postId + "?error=" + url(error.getMessage()));
        }
    }

    private void postVote(HttpExchange exchange, Models.User user, long postId) throws IOException {
        Map<String, String> form = Web.form(exchange);
        if (Web.validCsrf(exchange, form)) {
            store.votePost(postId, user.id, Integer.parseInt(form.getOrDefault("vote", "1")));
        }
        if (wantsJson(exchange)) {
            Optional<Models.Post> post = store.post(postId);
            if (post.isPresent()) {
                Web.json(exchange, voteJson(post.get().votes, user.id));
                return;
            }
        }
        String referer = exchange.getRequestHeaders().getFirst("Referer");
        Web.redirect(exchange, referer == null || referer.isBlank() ? "/" : referer);
    }

    private void commentVote(HttpExchange exchange, Models.User user, long commentId) throws IOException {
        Map<String, String> form = Web.form(exchange);
        if (Web.validCsrf(exchange, form)) {
            store.voteComment(commentId, user.id, Integer.parseInt(form.getOrDefault("vote", "1")));
        }
        if (wantsJson(exchange)) {
            Optional<Models.Comment> comment = store.comment(commentId);
            if (comment.isPresent()) {
                Web.json(exchange, voteJson(comment.get().votes, user.id));
                return;
            }
        }
        String referer = exchange.getRequestHeaders().getFirst("Referer");
        Web.redirect(exchange, referer == null || referer.isBlank() ? "/" : referer);
    }

    private boolean wantsJson(HttpExchange exchange) {
        String requested = exchange.getRequestHeaders().getFirst("X-Requested-With");
        String accept = exchange.getRequestHeaders().getFirst("Accept");
        return "fetch".equalsIgnoreCase(requested) || (accept != null && accept.contains("application/json"));
    }

    private String voteJson(java.util.Map<Long, Integer> votes, long userId) {
        return "{\"upvotes\":" + ForumStore.upvotes(votes)
                + ",\"downvotes\":" + ForumStore.downvotes(votes)
                + ",\"current_vote\":" + votes.getOrDefault(userId, 0) + "}";
    }

    private boolean hasGate(HttpExchange exchange) {
        return ForumStore.sha256(accessKey).equals(Web.cookies(exchange).get("gate_ok"));
    }

    private static String url(String value) {
        return java.net.URLEncoder.encode(value, java.nio.charset.StandardCharsets.UTF_8);
    }
}
