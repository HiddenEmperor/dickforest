package dickforest;

import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;

final class ForumStore {
    private static final DateTimeFormatter DAY_FORMAT = DateTimeFormatter.ofPattern("yyyy-MM-dd");
    private final Path dbPath;
    private Models.Snapshot data;

    ForumStore(Path dbPath) {
        this.dbPath = dbPath;
        this.data = load();
        ensureAdmin();
    }

    synchronized Models.User register(String username, String nickname, String password) {
        String normalized = username.trim().toLowerCase();
        if (normalized.isBlank() || nickname.trim().isBlank() || password.isBlank()) {
            throw new IllegalArgumentException("用户名、昵称和密码不能为空");
        }
        if (findUserByUsername(normalized).isPresent()) {
            throw new IllegalArgumentException("用户名已经存在");
        }
        Models.User user = new Models.User();
        user.id = data.nextUserId++;
        user.username = normalized;
        user.nickname = nickname.trim();
        user.passwordHash = sha256(password);
        user.admin = data.users.isEmpty();
        user.createdAt = LocalDateTime.now();
        data.users.add(user);
        save();
        return user;
    }

    synchronized Optional<Models.User> login(String username, String password) {
        return findUserByUsername(username.trim().toLowerCase())
                .filter(user -> user.passwordHash.equals(sha256(password)));
    }

    synchronized Optional<Models.User> user(long id) {
        return data.users.stream().filter(user -> user.id == id).findFirst();
    }

    synchronized List<Models.Post> posts(String category) {
        return data.posts.stream()
                .filter(post -> category == null || category.isBlank() || category.equals(post.category))
                .sorted(Comparator.comparing((Models.Post post) -> post.createdAt).reversed())
                .map(this::copyPost)
                .toList();
    }

    synchronized Optional<Models.Post> post(long id) {
        return data.posts.stream().filter(post -> post.id == id).findFirst().map(this::copyPost);
    }

    synchronized Models.Post createPost(long authorId, String title, String body, String category, List<String> imagePaths) {
        if (title.trim().isBlank()) {
            throw new IllegalArgumentException("标题不能为空");
        }
        if (body.trim().isBlank() && imagePaths.isEmpty()) {
            throw new IllegalArgumentException("正文和图片至少填写一个");
        }
        Models.Post post = new Models.Post();
        post.id = data.nextPostId++;
        post.authorId = authorId;
        post.title = title.trim();
        post.body = body.trim();
        post.imagePaths = new ArrayList<>(imagePaths);
        post.imagePath = imagePaths.isEmpty() ? "" : imagePaths.get(0);
        post.category = category == null || category.isBlank() ? "general" : category;
        post.createdAt = LocalDateTime.now();
        data.posts.add(post);
        save();
        return copyPost(post);
    }

    synchronized Models.Comment createComment(long postId, long authorId, String body, List<String> imagePaths) {
        if (body.trim().isBlank() && imagePaths.isEmpty()) {
            throw new IllegalArgumentException("评论和图片至少填写一个");
        }
        if (data.posts.stream().noneMatch(post -> post.id == postId)) {
            throw new IllegalArgumentException("帖子不存在");
        }
        Models.Comment comment = new Models.Comment();
        comment.id = data.nextCommentId++;
        comment.postId = postId;
        comment.authorId = authorId;
        comment.body = body.trim();
        comment.imagePaths = new ArrayList<>(imagePaths);
        comment.imagePath = imagePaths.isEmpty() ? "" : imagePaths.get(0);
        comment.createdAt = LocalDateTime.now();
        data.comments.add(comment);
        save();
        return copyComment(comment);
    }

    synchronized List<Models.Comment> comments(long postId) {
        return data.comments.stream()
                .filter(comment -> comment.postId == postId)
                .sorted(Comparator.comparing(comment -> comment.createdAt))
                .map(this::copyComment)
                .toList();
    }

    synchronized Optional<Models.Comment> comment(long commentId) {
        return data.comments.stream().filter(comment -> comment.id == commentId).findFirst().map(this::copyComment);
    }

    synchronized List<Models.Comment> recentComments(int limit) {
        return data.comments.stream()
                .sorted(Comparator.comparing((Models.Comment comment) -> comment.createdAt).reversed())
                .limit(limit)
                .map(this::copyComment)
                .toList();
    }

    synchronized void votePost(long postId, long userId, int vote) {
        Models.Post post = data.posts.stream().filter(item -> item.id == postId).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("帖子不存在"));
        toggleVote(post.votes, userId, vote);
        save();
    }

    synchronized void voteComment(long commentId, long userId, int vote) {
        Models.Comment comment = data.comments.stream().filter(item -> item.id == commentId).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("评论不存在"));
        toggleVote(comment.votes, userId, vote);
        save();
    }

    synchronized int postCount() {
        return data.posts.size();
    }

    synchronized int commentCount() {
        return data.comments.size();
    }

    synchronized String nickname(long userId) {
        return user(userId).map(user -> user.nickname).orElse("未知用户");
    }

    synchronized Optional<Models.Post> commentPost(long commentId) {
        return data.comments.stream()
                .filter(comment -> comment.id == commentId)
                .findFirst()
                .flatMap(comment -> post(comment.postId));
    }

    synchronized void organizeUploads(Path uploadRoot) {
        boolean changed = false;
        for (Models.Post post : data.posts) {
            List<String> normalized = normalizeImages(post.imagePath, post.imagePaths);
            List<String> moved = moveImages(uploadRoot, normalized, postDirectory(post));
            if (!moved.equals(normalized)) {
                post.imagePaths = moved;
                post.imagePath = moved.isEmpty() ? "" : moved.get(0);
                changed = true;
            }
            writeMetadata(uploadRoot, postDirectory(post), postMetadata(post));
        }
        for (Models.Comment comment : data.comments) {
            List<String> normalized = normalizeImages(comment.imagePath, comment.imagePaths);
            List<String> moved = moveImages(uploadRoot, normalized, commentDirectory(comment));
            if (!moved.equals(normalized)) {
                comment.imagePaths = moved;
                comment.imagePath = moved.isEmpty() ? "" : moved.get(0);
                changed = true;
            }
            writeMetadata(uploadRoot, commentDirectory(comment), commentMetadata(comment));
        }
        moveOrphanedRootImages(uploadRoot);
        if (changed) {
            save();
        }
    }

    private Optional<Models.User> findUserByUsername(String username) {
        return data.users.stream().filter(user -> user.username.equals(username)).findFirst();
    }

    private void ensureAdmin() {
        if (!data.users.isEmpty()) {
            return;
        }
        Models.User admin = new Models.User();
        admin.id = data.nextUserId++;
        admin.username = "admin";
        admin.nickname = "管理员";
        admin.passwordHash = sha256("admin123");
        admin.admin = true;
        admin.createdAt = LocalDateTime.now();
        data.users.add(admin);
        save();
    }

    private Models.Snapshot load() {
        if (!Files.exists(dbPath)) {
            return new Models.Snapshot();
        }
        try (ObjectInputStream input = new ObjectInputStream(Files.newInputStream(dbPath))) {
            return (Models.Snapshot) input.readObject();
        } catch (IOException | ClassNotFoundException error) {
            return new Models.Snapshot();
        }
    }

    private List<String> moveImages(Path uploadRoot, List<String> imageUrls, String targetDirectory) {
        List<String> moved = new ArrayList<>();
        int index = 1;
        for (String imageUrl : imageUrls) {
            if (imageUrl == null || imageUrl.isBlank()) {
                continue;
            }
            String relative = imageUrl.startsWith("/uploads/") ? imageUrl.substring("/uploads/".length()) : imageUrl;
            Path source = uploadRoot.resolve(relative).normalize();
            String fileName = source.getFileName() == null ? "image-" + index + ".jpg" : source.getFileName().toString();
            String extension = extension(fileName);
            String numberedName = String.format("%02d%s", index++, extension);
            Path target = uploadRoot.resolve(targetDirectory).resolve(numberedName).normalize();
            if (!Files.exists(source)) {
                moved.add(imageUrl);
                continue;
            }
            if (source.equals(target)) {
                moved.add("/uploads/" + targetDirectory + "/" + numberedName);
                continue;
            }
            try {
                Files.createDirectories(target.getParent());
                Files.move(source, target, StandardCopyOption.REPLACE_EXISTING);
                moved.add("/uploads/" + targetDirectory + "/" + numberedName);
            } catch (IOException error) {
                moved.add(imageUrl);
            }
        }
        return moved;
    }

    private void writeMetadata(Path uploadRoot, String directory, String content) {
        try {
            Path target = uploadRoot.resolve(directory).resolve("metadata.txt");
            Files.createDirectories(target.getParent());
            Files.writeString(target, content, java.nio.charset.StandardCharsets.UTF_8);
        } catch (IOException ignored) {
            // Metadata is helpful for inspection, but should never block serving the forum.
        }
    }

    private void moveOrphanedRootImages(Path uploadRoot) {
        try (var files = Files.list(uploadRoot)) {
            Path orphanedDir = uploadRoot.resolve("_orphaned").resolve(day(LocalDateTime.now()));
            files.filter(Files::isRegularFile)
                    .filter(path -> !path.getFileName().toString().equals("metadata.txt"))
                    .forEach(path -> {
                        try {
                            Files.createDirectories(orphanedDir);
                            Files.move(path, orphanedDir.resolve(path.getFileName()), StandardCopyOption.REPLACE_EXISTING);
                        } catch (IOException ignored) {
                            // Keep the original file if it cannot be moved.
                        }
                    });
        } catch (IOException ignored) {
            // Directory cleanup is best-effort.
        }
    }

    private String postDirectory(Models.Post post) {
        return "posts/" + day(post.createdAt) + "-post-" + post.id;
    }

    private String commentDirectory(Models.Comment comment) {
        return "comments/" + day(comment.createdAt) + "-post-" + comment.postId + "/comment-" + comment.id;
    }

    private String postMetadata(Models.Post post) {
        return """
                type=post
                post_id=%d
                author=%s
                category=%s
                created_at=%s
                title=%s
                body=%s
                """.formatted(
                post.id,
                nickname(post.authorId),
                post.category,
                post.createdAt,
                post.title,
                post.body
        );
    }

    private String commentMetadata(Models.Comment comment) {
        return """
                type=comment
                comment_id=%d
                post_id=%d
                author=%s
                created_at=%s
                body=%s
                """.formatted(
                comment.id,
                comment.postId,
                nickname(comment.authorId),
                comment.createdAt,
                comment.body
        );
    }

    private static String day(LocalDateTime value) {
        return (value == null ? LocalDateTime.now() : value).format(DAY_FORMAT);
    }

    private static String extension(String fileName) {
        String lower = fileName.toLowerCase();
        int dot = lower.lastIndexOf('.');
        if (dot >= 0 && dot < lower.length() - 1) {
            String extension = lower.substring(dot);
            if (extension.equals(".png") || extension.equals(".jpg") || extension.equals(".jpeg") || extension.equals(".gif") || extension.equals(".webp")) {
                return extension;
            }
        }
        return ".jpg";
    }

    private void save() {
        try {
            Files.createDirectories(dbPath.getParent());
            try (ObjectOutputStream output = new ObjectOutputStream(Files.newOutputStream(dbPath))) {
                output.writeObject(data);
            }
        } catch (IOException error) {
            throw new IllegalStateException("保存数据失败", error);
        }
    }

    private static void toggleVote(java.util.Map<Long, Integer> votes, long userId, int vote) {
        int normalized = vote > 0 ? 1 : -1;
        if (votes.getOrDefault(userId, 0) == normalized) {
            votes.remove(userId);
        } else {
            votes.put(userId, normalized);
        }
    }

    static int upvotes(java.util.Map<Long, Integer> votes) {
        return (int) votes.values().stream().filter(vote -> vote > 0).count();
    }

    static int downvotes(java.util.Map<Long, Integer> votes) {
        return (int) votes.values().stream().filter(vote -> vote < 0).count();
    }

    static String sha256(String value) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(value.getBytes(java.nio.charset.StandardCharsets.UTF_8)));
        } catch (Exception error) {
            throw new IllegalStateException(error);
        }
    }

    private Models.Post copyPost(Models.Post source) {
        Models.Post copy = new Models.Post();
        copy.id = source.id;
        copy.authorId = source.authorId;
        copy.title = source.title;
        copy.body = source.body;
        copy.imagePath = source.imagePath;
        copy.imagePaths = normalizeImages(source.imagePath, source.imagePaths);
        copy.category = source.category;
        copy.createdAt = source.createdAt;
        copy.updatedAt = source.updatedAt;
        copy.votes = new java.util.HashMap<>(source.votes);
        return copy;
    }

    private Models.Comment copyComment(Models.Comment source) {
        Models.Comment copy = new Models.Comment();
        copy.id = source.id;
        copy.postId = source.postId;
        copy.authorId = source.authorId;
        copy.body = source.body;
        copy.imagePath = source.imagePath;
        copy.imagePaths = normalizeImages(source.imagePath, source.imagePaths);
        copy.createdAt = source.createdAt;
        copy.updatedAt = source.updatedAt;
        copy.votes = new java.util.HashMap<>(source.votes);
        return copy;
    }

    private List<String> normalizeImages(String imagePath, List<String> imagePaths) {
        List<String> images = imagePaths == null ? new ArrayList<>() : new ArrayList<>(imagePaths);
        if (images.isEmpty() && imagePath != null && !imagePath.isBlank()) {
            images.add(imagePath);
        }
        return images;
    }
}
