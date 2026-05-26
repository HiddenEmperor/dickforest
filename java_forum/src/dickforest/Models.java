package dickforest;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class Models {
    private Models() {}

    static final class User implements Serializable {
        long id;
        String username;
        String nickname;
        String passwordHash;
        boolean admin;
        LocalDateTime createdAt;
    }

    static final class Post implements Serializable {
        long id;
        long authorId;
        String title;
        String body;
        String imagePath;
        List<String> imagePaths = new ArrayList<>();
        String category;
        LocalDateTime createdAt;
        LocalDateTime updatedAt;
        Map<Long, Integer> votes = new HashMap<>();
    }

    static final class Comment implements Serializable {
        long id;
        long postId;
        long authorId;
        String body;
        String imagePath;
        List<String> imagePaths = new ArrayList<>();
        LocalDateTime createdAt;
        LocalDateTime updatedAt;
        Map<Long, Integer> votes = new HashMap<>();
    }

    static final class Snapshot implements Serializable {
        long nextUserId = 1;
        long nextPostId = 1;
        long nextCommentId = 1;
        List<User> users = new ArrayList<>();
        List<Post> posts = new ArrayList<>();
        List<Comment> comments = new ArrayList<>();
    }
}
