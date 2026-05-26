package dickforest;

import java.util.List;
import java.util.Optional;

final class Renderer {
    private final ForumStore store;

    Renderer(ForumStore store) {
        this.store = store;
    }

    String gate(String error) {
        String body = """
            <form class="auth-form" method="post" action="/gate">
              <label>访问密钥</label>
              <input type="password" name="access_key" autocomplete="current-password" required>
              <button type="submit">进入论坛</button>
            </form>
            """;
        return authShell("访问密钥", "输入密钥后继续访问。", body, error);
    }

    String login(String csrf, String error) {
        String body = """
            <div class="tabs"><a class="active" href="/login">登录</a><a href="/register">注册</a></div>
            <form class="auth-form" method="post" action="/login">
              <input type="hidden" name="csrf" value="%s">
              <label>用户名</label>
              <input type="text" name="username" autocomplete="username" required>
              <label>密码</label>
              <input type="password" name="password" autocomplete="current-password" required>
              <button type="submit">登录</button>
            </form>
            """.formatted(Web.escape(csrf));
        return authShell("登录", "用固定昵称继续参与讨论。", body, error);
    }

    String register(String csrf, String error) {
        String body = """
            <div class="tabs"><a href="/login">登录</a><a class="active" href="/register">注册</a></div>
            <form class="auth-form" method="post" action="/register">
              <input type="hidden" name="csrf" value="%s">
              <label>用户名</label>
              <input type="text" name="username" autocomplete="username" required>
              <label>昵称</label>
              <input type="text" name="nickname" required>
              <label>密码</label>
              <input type="password" name="password" autocomplete="new-password" required>
              <button type="submit">注册</button>
            </form>
            """.formatted(Web.escape(csrf));
        return authShell("注册", "创建账号后开始参与讨论。", body, error);
    }

    String forum(Models.User user, String csrf, String category, String notice, String error) {
        List<Models.Post> posts = store.posts(category);
        StringBuilder cards = new StringBuilder();
        for (Models.Post post : posts) {
            cards.append(postCard(post, user, csrf));
        }
        if (cards.isEmpty()) {
            cards.append("<article class=\"post-card empty\">这个分区还没有帖子。</article>");
        }

        String categoryNav = categoryLink("", "全部", category) + categoryLink("general", "综合", category)
                + categoryLink("study", "学习", category) + categoryLink("project", "项目", category)
                + categoryLink("life", "生活", category);

        return page("""
            <div class="shell">
              <section class="hero">
                <div class="hero-head">
                  <div class="hero-copy">
                    <span class="eyebrow">Treehole Echo</span>
                    <h1>树洞回声</h1>
                    <p>按主题浏览讨论，快速进入不同分类下正在发生的交流。</p>
                  </div>
                  <div class="toolbar">
                    <span class="nav-link">%s</span>
                    <a class="nav-link" href="/logout">退出</a>
                  </div>
                </div>
                <div class="hero-stats">
                  <article class="hero-stat"><strong>%d</strong><span>主题总数</span></article>
                  <article class="hero-stat"><strong>%d</strong><span>回复总数</span></article>
                  <article class="hero-stat"><strong>最近</strong><span>按时间排序</span></article>
                  <article class="hero-stat"><strong>互动</strong><span>点赞与回复</span></article>
                </div>
                <div class="category-bar">%s</div>
              </section>
              <div class="forum-grid">
                <main class="feed">%s%s%s</main>
                <aside class="sidebar">
                  <section class="composer">
                    <h2>发布主题</h2>
                    <p style="margin: 12px 0 18px;">以 <strong>%s</strong> 的身份开始一场新的讨论。</p>
                    <form method="post" action="/posts" enctype="multipart/form-data">
                      <input type="hidden" name="csrf" value="%s">
                      <label>分类</label>
                      <select name="category">
                        <option value="general">综合</option>
                        <option value="study">学习</option>
                        <option value="project">项目</option>
                        <option value="life">生活</option>
                      </select>
                      <label>标题</label>
                      <input type="text" name="title" maxlength="80" required>
                      <label>正文</label>
                      <textarea name="body" rows="6" maxlength="4000"></textarea>
                      <label>图片</label>
                      %s
                      <button type="submit">发布主题</button>
                    </form>
                  </section>
                  <section class="reply-panel">
                    <h2>最近回复</h2>
                    <div class="reply-list">%s</div>
                  </section>
                </aside>
              </div>
            </div>
            """.formatted(
                Web.escape(user.nickname),
                store.postCount(),
                store.commentCount(),
                categoryNav,
                flash("ok", notice),
                flash("err", error),
                cards,
                Web.escape(user.nickname),
                Web.escape(csrf),
                uploadPicker("post-image"),
                recentReplies()
        ));
    }

    String post(Models.User user, Models.Post post, String csrf, String notice, String error) {
        String comments = "";
        for (Models.Comment comment : store.comments(post.id)) {
            comments += commentCard(comment, user, csrf);
        }
        if (comments.isBlank()) {
            comments = "<article class=\"comment-card empty\">还没有回复，来坐第一排。</article>";
        }

        return page("""
            <div class="shell narrow">
              <section class="hero">
                <div class="post-head">
                  <div><span class="eyebrow">%s</span><h1>%s</h1></div>
                  <div class="meta">%s</div>
                </div>
                <p>发布者：<strong>%s</strong></p>
                <div class="toolbar"><a class="nav-link" href="/">返回首页</a><a class="nav-link" href="/logout">退出</a></div>
              </section>
              <div class="content-grid">
                <main class="stack">
                  %s%s
                  <article class="post-panel">
                    <div class="post-body">%s</div>
                    %s
                    <div class="post-panel-footer">%s</div>
                  </article>
                  <section class="stack">%s</section>
                </main>
                <aside class="stack">
                  <section class="composer">
                    <h2>发表评论</h2>
                    <form method="post" action="/posts/%d/comments" enctype="multipart/form-data">
                      <input type="hidden" name="csrf" value="%s">
                      <textarea name="body" rows="8" maxlength="3000"></textarea>
                      <label>图片</label>
                      %s
                      <button type="submit">发布回复</button>
                    </form>
                  </section>
                </aside>
              </div>
            </div>
            """.formatted(
                categoryName(post.category),
                Web.escape(post.title),
                Web.time(post.createdAt),
                Web.escape(store.nickname(post.authorId)),
                flash("ok", notice),
                flash("err", error),
                Web.text(post.body),
                imageHtml(post.imagePaths, "post-detail-image"),
                voteForms("post", post.id, csrf, post.votes, user.id),
                comments,
                post.id,
                Web.escape(csrf),
                uploadPicker("comment-image")
        ));
    }

    private String authShell(String title, String subtitle, String body, String error) {
        return page("""
            <div class="auth-shell">
              <section class="auth-hero">
                <span class="eyebrow">Treehole Echo</span>
                <h1>树洞回声</h1>
                <p class="lede">一个安静、清晰、适合沉淀内容的讨论空间。</p>
                <div class="stat-grid">
                  <article class="stat-card"><strong>发帖</strong><span>围绕学习、项目、生活与兴趣发起主题。</span></article>
                  <article class="stat-card"><strong>回复</strong><span>在帖子下连续交流，补充信息与观点。</span></article>
                  <article class="stat-card"><strong>身份</strong><span>用固定昵称参与讨论，保留自己的风格。</span></article>
                </div>
              </section>
              <main class="auth-panel">
                %s
                <h2>%s</h2>
                <p>%s</p>
                %s
              </main>
            </div>
            """.formatted(flash("err", error), Web.escape(title), Web.escape(subtitle), body));
    }

    private String postCard(Models.Post post, Models.User user, String csrf) {
        int commentCount = store.comments(post.id).size();
        return """
            <article class="post-card">
              <div class="post-head">
                <div>
                  <div class="badge-row"><span class="badge">%s</span></div>
                  <a class="post-link" href="/posts/%d"><h2>%s</h2></a>
                  <p class="post-author">%s · %s</p>
                </div>
                <div class="post-aside"><span class="counter">%d 条回复</span></div>
              </div>
              <div class="post-body">%s</div>
              %s
              <div class="post-footer">
                <a class="inline-link" href="/posts/%d">查看详情</a>
                %s
              </div>
            </article>
            """.formatted(
                categoryName(post.category),
                post.id,
                Web.escape(post.title),
                Web.escape(store.nickname(post.authorId)),
                Web.time(post.createdAt),
                commentCount,
                excerpt(post.body, 180),
                imageHtml(post.imagePaths, "post-thumb"),
                post.id,
                voteForms("post", post.id, csrf, post.votes, user.id)
        );
    }

    private String commentCard(Models.Comment comment, Models.User user, String csrf) {
        return """
            <article class="comment-card">
              <div class="comment-head">
                <strong>%s</strong><span class="meta">%s</span>
              </div>
              <div class="comment-body">%s</div>
              %s
              <div class="comment-actions">%s</div>
            </article>
            """.formatted(
                Web.escape(store.nickname(comment.authorId)),
                Web.time(comment.createdAt),
                Web.text(comment.body),
                imageHtml(comment.imagePaths, "comment-thumb"),
                voteForms("comment", comment.id, csrf, comment.votes, user.id)
        );
    }

    private String voteForms(String type, long id, String csrf, java.util.Map<Long, Integer> votes, long userId) {
        int current = votes.getOrDefault(userId, 0);
        String upIcon = "<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M9 21H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h4v11Zm2-11 3-7c.2-.6.8-1 1.5-1H16a2 2 0 0 1 2 2v4h2.8c1.3 0 2.2 1.3 1.8 2.5l-2.1 7A2 2 0 0 1 18.6 19H11V10Z\" fill=\"currentColor\"/></svg>";
        String downIcon = "<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M15 3h4a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-4V3Zm-2 11-3 7c-.2.6-.8 1-1.5 1H8a2 2 0 0 1-2-2v-4H3.2C1.9 16 .9 14.7 1.3 13.5l2.1-7A2 2 0 0 1 5.4 5H13v9Z\" fill=\"currentColor\"/></svg>";
        return """
            <div class="vote-controls" data-vote-controls>
              <form class="vote-form" method="post" action="/%ss/%d/vote"><input type="hidden" name="csrf" value="%s"><input type="hidden" name="vote" value="1"><button class="vote-btn%s" title="点赞" data-vote-button="up">%s<span data-vote-count="up">%d</span></button></form>
              <form class="vote-form" method="post" action="/%ss/%d/vote"><input type="hidden" name="csrf" value="%s"><input type="hidden" name="vote" value="-1"><button class="vote-btn down%s" title="拉踩" data-vote-button="down">%s<span data-vote-count="down">%d</span></button></form>
            </div>
            """.formatted(
                type, id, Web.escape(csrf), current == 1 ? " active" : "", upIcon, ForumStore.upvotes(votes),
                type, id, Web.escape(csrf), current == -1 ? " active" : "", downIcon, ForumStore.downvotes(votes)
        );
    }

    private String imageHtml(List<String> imagePaths, String cssClass) {
        if (imagePaths == null || imagePaths.isEmpty()) {
            return "";
        }
        StringBuilder urls = new StringBuilder();
        StringBuilder dots = new StringBuilder();
        for (int i = 0; i < imagePaths.size(); i++) {
            if (i > 0) {
                urls.append("|");
            }
            urls.append(Web.escape(imagePaths.get(i)));
            dots.append("<span class=\"image-gallery-dot").append(i == 0 ? " active" : "").append("\" data-gallery-dot=\"").append(i).append("\"></span>");
        }
        String nav = imagePaths.size() > 1
                ? "<button type=\"button\" class=\"image-gallery-nav image-gallery-prev\" data-gallery-prev aria-label=\"查看上一张\">‹</button><button type=\"button\" class=\"image-gallery-nav image-gallery-next\" data-gallery-next aria-label=\"查看下一张\">›</button>"
                : "";
        return """
            <div class="image-gallery %s" data-image-gallery data-gallery-images="%s" data-gallery-index="0">
              <div class="image-gallery-frame">
                %s
                <button type="button" class="image-lightbox-trigger" data-gallery-open>
                  <img class="image-gallery-image" src="%s" alt="上传图片" loading="lazy" data-gallery-image>
                </button>
              </div>
              <div class="image-gallery-meta"><span data-gallery-counter>1 / %d</span><div class="image-gallery-dots">%s</div></div>
            </div>
            """.formatted(cssClass, urls, nav, Web.escape(imagePaths.get(0)), imagePaths.size(), dots);
    }

    private String uploadPicker(String id) {
        return """
            <div class="upload-picker" data-upload-picker>
              <input class="upload-input" id="%s" type="file" name="image" accept="image/png,image/jpeg,image/gif,image/webp" multiple data-upload-input>
              <label class="upload-label" for="%s">
                <span class="upload-plus">+</span>
                <span>
                  <strong>添加图片</strong>
                  <span class="upload-helper">支持 png、jpg、gif、webp</span>
                </span>
              </label>
              <div class="upload-status" data-upload-status>未选择图片</div>
              <div class="upload-preview" data-upload-preview hidden>
                <div class="upload-preview-title">上传预览</div>
                <div class="upload-preview-grid"></div>
              </div>
            </div>
            """.formatted(id, id);
    }

    private String recentReplies() {
        StringBuilder html = new StringBuilder();
        for (Models.Comment comment : store.recentComments(5)) {
            Optional<Models.Post> post = store.commentPost(comment.id);
            if (post.isEmpty()) {
                continue;
            }
            html.append("""
                <article class="reply-card">
                  <div class="reply-card-head"><strong>%s</strong><span class="meta">%s</span></div>
                  <div class="reply-excerpt">%s</div>
                  <a class="inline-link reply-link" href="/posts/%d">%s</a>
                </article>
                """.formatted(
                    Web.escape(store.nickname(comment.authorId)),
                    Web.time(comment.createdAt),
                    excerpt(comment.body, 80),
                    post.get().id,
                    Web.escape(post.get().title)
            ));
        }
        return html.isEmpty() ? "<p>暂无回复。</p>" : html.toString();
    }

    private String categoryLink(String slug, String label, String current) {
        boolean active = (current == null || current.isBlank()) ? slug.isBlank() : slug.equals(current);
        String href = slug.isBlank() ? "/" : "/?category=" + slug;
        return "<a class=\"category-link " + (active ? "active" : "") + "\" href=\"" + href + "\">" + label + "</a>";
    }

    private static String categoryName(String slug) {
        return switch (slug == null ? "" : slug) {
            case "study" -> "学习";
            case "project" -> "项目";
            case "life" -> "生活";
            default -> "综合";
        };
    }

    private static String excerpt(String body, int max) {
        String text = body == null ? "" : body.strip();
        if (text.length() > max) {
            text = text.substring(0, max) + "...";
        }
        return Web.text(text);
    }

    private static String flash(String type, String value) {
        if (value == null || value.isBlank()) {
            return "";
        }
        return "<div class=\"flash " + type + "\">" + Web.escape(value) + "</div>";
    }

    private String page(String body) {
        return """
            <!doctype html>
            <html lang="zh-CN">
            <head>
              <meta charset="utf-8">
              <meta name="viewport" content="width=device-width, initial-scale=1">
              <title>树洞回声</title>
              <style>%s</style>
            </head>
            <body>%s%s</body>
            </html>
            """.formatted(styles(), body, uploadScript());
    }

    private String styles() {
        return """
            :root { --bg:#ecdfcb; --bg-deep:#e2d0b7; --panel:rgba(255,251,245,.95); --panel-soft:rgba(255,247,238,.74); --ink:#1f2937; --muted:#6b7280; --line:#d8c3ac; --accent:#983b18; --accent-deep:#7c2d12; --accent-soft:#f5dfcf; --ok:#166534; --ok-bg:#dcfce7; --err:#991b1b; --err-bg:#fee2e2; }
            * { box-sizing: border-box; }
            body { margin:0; min-height:100vh; color:var(--ink); font-family:Georgia,"Times New Roman",serif; background:radial-gradient(circle at top left,rgba(152,59,24,.18),transparent 24%),radial-gradient(circle at right 20%,rgba(31,41,55,.08),transparent 28%),linear-gradient(135deg,var(--bg-deep),var(--bg)); overflow-y:auto; }
            input, textarea, button, select { font:inherit; }
            input[type="text"], input[type="password"], textarea, select { width:100%; border:1px solid var(--line); border-radius:16px; padding:14px 16px; background:rgba(255,255,255,.86); color:var(--ink); outline:none; }
            textarea { resize:vertical; line-height:1.7; }
            button { display:inline-flex; align-items:center; justify-content:center; gap:8px; border:0; border-radius:999px; background:var(--accent); color:#fff; padding:12px 18px; min-height:44px; line-height:1.2; cursor:pointer; }
            label { display:block; margin:14px 0 8px; color:var(--muted); font-size:14px; }
            h1 { font-size:clamp(36px,6vw,64px); line-height:.98; margin:16px 0 10px; }
            h2 { margin:0; font-size:28px; }
            p { margin:0; color:var(--muted); line-height:1.8; }
            a { color:inherit; }
            .shell { width:min(1280px,calc(100% - 32px)); margin:16px auto 36px; display:grid; gap:20px; }
            .shell.narrow { width:min(1180px,calc(100% - 32px)); margin-top:26px; }
            .hero,.composer,.post-card,.reply-panel,.post-panel,.comment-card,.auth-hero,.auth-panel { background:var(--panel); border:1px solid var(--line); border-radius:24px; box-shadow:0 20px 60px rgba(31,41,55,.10); }
            .hero { padding:28px 28px 24px; position:relative; overflow:hidden; }
            .hero::before,.auth-hero::before { content:""; position:absolute; inset:0; background:radial-gradient(circle at top right,rgba(152,59,24,.14),transparent 24%),linear-gradient(120deg,rgba(255,255,255,.14),transparent 36%); pointer-events:none; }
            .hero-head,.post-head,.toolbar,.category-bar,.post-footer,.comment-head,.comment-actions { display:flex; gap:12px; align-items:center; justify-content:space-between; flex-wrap:wrap; }
            .toolbar,.category-bar { justify-content:flex-start; }
            .hero-copy { max-width:720px; }
            .eyebrow { display:inline-flex; align-items:center; padding:6px 10px; border-radius:999px; background:var(--accent-soft); color:var(--accent); font-size:13px; letter-spacing:.08em; text-transform:uppercase; }
            .hero-stats,.stat-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin-top:22px; }
            .stat-grid { grid-template-columns:repeat(3,minmax(0,1fr)); margin:28px 0; }
            .hero-stat,.stat-card { border:1px solid var(--line); border-radius:18px; padding:14px 16px; background:var(--panel-soft); }
            .hero-stat strong,.stat-card strong { display:block; font-size:24px; margin-bottom:6px; }
            .category-bar { margin-top:24px; padding-top:4px; }
            .nav-link,.category-link,.inline-link { display:inline-flex; align-items:center; justify-content:center; color:var(--muted); text-decoration:none; padding:10px 14px; min-height:44px; border-radius:999px; background:rgba(255,255,255,.62); border:1px solid var(--line); }
            .category-link.active { background:var(--accent-soft); color:var(--accent-deep); }
            .forum-grid,.content-grid { display:grid; grid-template-columns:minmax(0,1fr) 340px; gap:20px; align-items:start; }
            .content-grid { grid-template-columns:minmax(0,1fr) 320px; margin-top:26px; }
            .feed,.stack,.sidebar { display:block; }
            .feed > * + *,.stack > * + *,.sidebar > * + * { margin-top:18px; }
            .composer,.reply-panel,.post-card,.post-panel,.comment-card { padding:22px; }
            .composer { background:linear-gradient(180deg,rgba(255,255,255,.64),rgba(255,255,255,.9)),var(--panel); }
            .post-link { text-decoration:none; }
            .post-author { margin-top:10px; }
            .post-body,.comment-body { white-space:normal; line-height:1.85; font-size:17px; color:var(--ink); margin-top:14px; }
            .image-frame { display:flex; align-items:center; justify-content:center; width:100%; margin-top:16px; padding:12px; border:1px solid var(--line); border-radius:18px; background:rgba(255,255,255,.75); box-shadow:none; cursor:pointer; }
            .image-frame img { display:block; width:100%; height:100%; object-fit:contain; border-radius:14px; }
            .post-thumb { height:300px; }
            .comment-thumb { height:240px; }
            .badge { display:inline-flex; padding:7px 10px; border-radius:999px; background:#f1e9df; color:var(--accent-deep); font-size:13px; }
            .counter,.meta { color:var(--muted); font-size:13px; }
            .post-footer,.post-panel-footer,.comment-actions { margin-top:18px; padding-top:14px; border-top:1px solid var(--line); }
            .vote-controls { display:inline-flex; align-items:center; gap:8px; margin-left:auto; }
            .vote-controls form { display:inline-flex; }
            .vote-btn { display:inline-flex; align-items:center; justify-content:center; gap:8px; min-width:74px; min-height:40px; padding:8px 12px; border-radius:999px; border:1px solid var(--line); background:rgba(255,255,255,.72); color:var(--muted); box-shadow:none; }
            .vote-btn svg { width:18px; height:18px; }
            .vote-btn.active { background:rgba(21,128,61,.12); border-color:rgba(21,128,61,.22); color:#166534; }
            .vote-btn.down.active { background:rgba(185,28,28,.10); border-color:rgba(185,28,28,.18); color:#b91c1c; }
            .reply-list,.reply-card { display:grid; gap:12px; }
            .reply-card { padding:14px; border-radius:18px; border:1px solid var(--line); background:rgba(255,255,255,.58); }
            .reply-card-head { display:flex; gap:10px; align-items:center; justify-content:space-between; flex-wrap:wrap; }
            .reply-excerpt { font-size:14px; color:var(--muted); line-height:1.7; }
            .reply-link { width:100%; }
            .flash { border-radius:16px; padding:12px 14px; margin-bottom:14px; overflow:hidden; transition:height 420ms linear,opacity 320ms linear,margin-bottom 420ms linear,padding-top 420ms linear,padding-bottom 420ms linear,border-width 420ms linear; }
            .flash.ok { background:var(--ok-bg); color:var(--ok); }
            .flash.err { background:var(--err-bg); color:var(--err); }
            .image-gallery { position:relative; margin-top:16px; }
            .image-gallery-frame { position:relative; display:flex; align-items:center; justify-content:center; overflow:hidden; border-radius:18px; border:1px solid var(--line); background:rgba(255,255,255,.75); padding:12px 52px; min-height:320px; }
            .comment-thumb .image-gallery-frame { min-height:360px; }
            .post-panel .image-gallery-frame,.post-detail-image .image-gallery-frame { min-height:520px; }
            .image-lightbox-trigger { width:100%; padding:0; min-height:0; border:0; background:transparent; color:inherit; box-shadow:none; }
            .image-gallery-image { display:block; width:100%; height:296px; object-fit:contain; object-position:center; border-radius:14px; background:transparent; }
            .comment-thumb .image-gallery-image { height:336px; }
            .post-panel .image-gallery-image,.post-detail-image .image-gallery-image { height:496px; }
            .image-gallery-nav { position:absolute; top:50%; transform:translateY(-50%); width:38px; min-width:38px; min-height:38px; padding:0; border-radius:999px; background:rgba(255,255,255,.92); color:var(--ink); border:1px solid var(--line); z-index:2; box-shadow:none; }
            .image-gallery-prev { left:10px; }
            .image-gallery-next { right:10px; }
            .image-gallery-meta { margin-top:10px; display:flex; align-items:center; justify-content:center; gap:8px; color:var(--muted); font-size:13px; }
            .image-gallery-dots { display:flex; gap:6px; align-items:center; }
            .image-gallery-dot { width:7px; height:7px; border-radius:999px; background:rgba(107,114,128,.25); }
            .image-gallery-dot.active { background:var(--accent); }
            .lightbox { position:fixed; inset:0; display:none; align-items:center; justify-content:center; padding:24px; background:rgba(17,24,39,.78); z-index:30; }
            .lightbox.open { display:flex; }
            .lightbox img { max-width:min(96vw,1180px); max-height:90vh; object-fit:contain; border-radius:18px; background:#fff; }
            .lightbox-close { position:fixed; top:18px; right:18px; width:44px; min-width:44px; padding:0; background:rgba(255,255,255,.92); color:var(--ink); box-shadow:none; }
            .upload-picker { margin-top:12px; width:100%; min-width:0; padding:0; border-radius:18px; outline:none; }
            .upload-input { position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0; }
            .upload-label { display:flex; align-items:center; justify-content:flex-start; gap:12px; width:100%; min-width:0; padding:12px 16px; border-radius:18px; border:1px dashed var(--line); background:rgba(255,255,255,.72); color:var(--muted); cursor:pointer; transition:transform 120ms ease,border-color 120ms ease,background 120ms ease; }
            .upload-label:hover { transform:translateY(-1px); border-color:var(--accent); background:rgba(255,255,255,.9); }
            .upload-label strong { display:block; color:var(--ink); margin-bottom:2px; }
            .upload-plus { display:inline-flex; align-items:center; justify-content:center; flex:0 0 34px; width:34px; height:34px; border-radius:12px; background:var(--accent-soft); color:var(--accent-deep); font-size:24px; line-height:1; }
            .upload-helper { display:block; color:var(--muted); font-size:13px; line-height:1.5; }
            .upload-status { margin-top:6px; color:var(--accent-deep); font-size:13px; line-height:1.5; word-break:break-word; }
            .upload-preview { margin-top:12px; margin-bottom:12px; display:grid; gap:10px; }
            .upload-preview-title { display:flex; align-items:center; justify-content:center; color:rgba(91,74,58,.5); font-size:13px; line-height:1.4; letter-spacing:.08em; margin-bottom:4px; }
            .upload-preview-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; align-items:stretch; }
            .upload-preview-image { display:block; width:100%; height:180px; object-fit:cover; object-position:center; border-radius:18px; border:1px solid var(--line); background:rgba(255,255,255,.82); }
            .empty { color:var(--muted); }
            .auth-shell { width:min(1180px,100%); margin:24px auto; min-height:calc(100vh - 48px); display:grid; grid-template-columns:1.1fr .9fr; gap:22px; align-items:stretch; padding:0 20px; }
            .auth-hero,.auth-panel { padding:34px; position:relative; overflow:hidden; border-radius:30px; box-shadow:0 24px 72px rgba(31,41,55,.12); }
            .auth-panel { display:flex; flex-direction:column; justify-content:center; backdrop-filter:blur(10px); }
            .lede { max-width:620px; font-size:18px; }
            .tabs { display:grid; grid-template-columns:1fr 1fr; gap:8px; padding:6px; border-radius:18px; background:#efe1d1; margin-bottom:20px; }
            .tabs a { text-decoration:none; text-align:center; color:var(--muted); padding:12px 14px; border-radius:14px; }
            .tabs a.active { background:#fff; color:var(--ink); box-shadow:0 8px 20px rgba(31,41,55,.08); }
            .auth-form button { margin-top:18px; min-height:48px; }
            @media (max-width:980px) { .forum-grid,.content-grid,.auth-shell { grid-template-columns:1fr; } .hero-stats,.stat-grid { grid-template-columns:1fr 1fr; } }
            @media (max-width:640px) { .shell,.shell.narrow,.auth-shell { width:min(100%,calc(100% - 18px)); margin:16px auto 30px; } .hero,.composer,.post-card,.reply-panel,.post-panel,.comment-card,.auth-hero,.auth-panel { border-radius:20px; padding-left:16px; padding-right:16px; } .hero-stats,.stat-grid { grid-template-columns:1fr; } .nav-link,.category-link,.inline-link { width:100%; } .post-footer,.comment-actions { align-items:stretch; } .vote-controls,.vote-controls form,.vote-btn { width:100%; } }
            """;
    }

    private String uploadScript() {
        return """
            <div class="lightbox" data-lightbox><button type="button" class="lightbox-close" data-lightbox-close>×</button><img src="" alt="放大图片" data-lightbox-image></div>
            <script>
              document.querySelectorAll('.vote-form').forEach((form) => {
                form.addEventListener('submit', async (event) => {
                  event.preventDefault();
                  const controls = form.closest('[data-vote-controls]');
                  const button = form.querySelector('button[type="submit"], button');
                  if (!controls || !button) return;
                  const upButton = controls.querySelector('[data-vote-button="up"]');
                  const downButton = controls.querySelector('[data-vote-button="down"]');
                  const upCount = controls.querySelector('[data-vote-count="up"]');
                  const downCount = controls.querySelector('[data-vote-count="down"]');
                  const vote = new FormData(form).get('vote') === '1' ? 1 : -1;
                  const wasUp = upButton?.classList.contains('active');
                  const wasDown = downButton?.classList.contains('active');
                  const oldUp = Number(upCount?.textContent || 0);
                  const oldDown = Number(downCount?.textContent || 0);

                  let nextUp = oldUp;
                  let nextDown = oldDown;
                  if (vote === 1) {
                    nextUp += wasUp ? -1 : 1;
                    if (wasDown) nextDown -= 1;
                    upButton?.classList.toggle('active', !wasUp);
                    downButton?.classList.remove('active');
                  } else {
                    nextDown += wasDown ? -1 : 1;
                    if (wasUp) nextUp -= 1;
                    downButton?.classList.toggle('active', !wasDown);
                    upButton?.classList.remove('active');
                  }
                  if (upCount) upCount.textContent = String(Math.max(0, nextUp));
                  if (downCount) downCount.textContent = String(Math.max(0, nextDown));

                  const body = new URLSearchParams(new FormData(form));
                  button.disabled = true;
                  try {
                    const response = await fetch(form.action, {
                      method: 'POST',
                      headers: {
                        'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
                        'Accept': 'application/json',
                        'X-Requested-With': 'fetch',
                      },
                      body,
                      credentials: 'same-origin',
                    });
                    if (!response.ok) throw new Error(`HTTP ${response.status}`);
                    const payload = await response.json();
                    if (upCount) upCount.textContent = String(payload.upvotes ?? 0);
                    if (downCount) downCount.textContent = String(payload.downvotes ?? 0);
                    if (upButton) upButton.classList.toggle('active', payload.current_vote === 1);
                    if (downButton) downButton.classList.toggle('active', payload.current_vote === -1);
                  } catch (error) {
                    if (upCount) upCount.textContent = String(oldUp);
                    if (downCount) downCount.textContent = String(oldDown);
                    if (upButton) upButton.classList.toggle('active', wasUp);
                    if (downButton) downButton.classList.toggle('active', wasDown);
                    form.submit();
                  } finally {
                    button.disabled = false;
                  }
                });
              });

              document.querySelectorAll('[data-upload-picker]').forEach((picker) => {
                try {
                const input = picker.querySelector('[data-upload-input]');
                const status = picker.querySelector('[data-upload-status]');
                const preview = picker.querySelector('[data-upload-preview]');
                const grid = picker.querySelector('.upload-preview-grid');
                if (!input || !status || !preview || !grid) return;
                const fileStore = new DataTransfer();
                function syncInput() {
                  input.files = fileStore.files;
                  grid.innerHTML = '';
                  const files = Array.from(input.files || []);
                  if (!files.length) {
                    status.textContent = '未选择图片';
                    preview.hidden = true;
                    return;
                  }
                  status.textContent = `已选择 ${files.length} 张图片`;
                  files.forEach((file) => {
                    const image = document.createElement('img');
                    image.className = 'upload-preview-image';
                    image.alt = '上传预览';
                    image.src = URL.createObjectURL(file);
                    grid.appendChild(image);
                  });
                  preview.hidden = false;
                }
                function addFiles(files) {
                  Array.from(files || []).filter((file) => file.type.startsWith('image/')).forEach((file) => fileStore.items.add(file));
                  syncInput();
                }
                input.addEventListener('change', () => {
                  fileStore.items.clear();
                  addFiles(input.files);
                });
                const form = picker.closest('form');
                if (form) {
                  form.addEventListener('paste', (event) => {
                    const files = Array.from(event.clipboardData?.files || []).filter((file) => file.type.startsWith('image/'));
                    if (files.length) {
                      event.preventDefault();
                      addFiles(files);
                    }
                  });
                }
                } catch (error) {
                  console.warn('upload picker unavailable', error);
                }
              });

              function updateGallery(gallery, nextIndex) {
                const images = (gallery.dataset.galleryImages || '').split('|').filter(Boolean);
                if (!images.length) return;
                const index = ((nextIndex % images.length) + images.length) % images.length;
                gallery.dataset.galleryIndex = String(index);
                const image = gallery.querySelector('[data-gallery-image]');
                const counter = gallery.querySelector('[data-gallery-counter]');
                if (image) image.src = images[index];
                if (counter) counter.textContent = `${index + 1} / ${images.length}`;
                gallery.querySelectorAll('[data-gallery-dot]').forEach((dot, dotIndex) => dot.classList.toggle('active', dotIndex === index));
              }

              document.querySelectorAll('[data-image-gallery]').forEach((gallery) => {
                const prev = gallery.querySelector('[data-gallery-prev]');
                const next = gallery.querySelector('[data-gallery-next]');
                const open = gallery.querySelector('[data-gallery-open]');
                if (prev) prev.addEventListener('click', () => updateGallery(gallery, Number(gallery.dataset.galleryIndex || 0) - 1));
                if (next) next.addEventListener('click', () => updateGallery(gallery, Number(gallery.dataset.galleryIndex || 0) + 1));
                gallery.querySelectorAll('[data-gallery-dot]').forEach((dot) => dot.addEventListener('click', () => updateGallery(gallery, Number(dot.dataset.galleryDot || 0))));
                if (open) open.addEventListener('click', () => {
                  const images = (gallery.dataset.galleryImages || '').split('|').filter(Boolean);
                  const index = Number(gallery.dataset.galleryIndex || 0);
                  const lightbox = document.querySelector('[data-lightbox]');
                  const image = document.querySelector('[data-lightbox-image]');
                  if (lightbox && image && images[index]) {
                    image.src = images[index];
                    lightbox.classList.add('open');
                  }
                });
              });

              document.querySelector('[data-lightbox-close]')?.addEventListener('click', () => document.querySelector('[data-lightbox]')?.classList.remove('open'));
              document.querySelector('[data-lightbox]')?.addEventListener('click', (event) => {
                if (event.target.matches('[data-lightbox]')) event.currentTarget.classList.remove('open');
              });

              document.querySelectorAll('.flash').forEach((node) => {
                window.setTimeout(() => {
                  const computed = window.getComputedStyle(node);
                  node.style.height = `${node.offsetHeight}px`;
                  node.style.opacity = '1';
                  node.style.marginBottom = computed.marginBottom;
                  node.style.paddingTop = computed.paddingTop;
                  node.style.paddingBottom = computed.paddingBottom;
                  node.style.borderWidth = computed.borderWidth;
                  window.requestAnimationFrame(() => {
                    node.style.height = '0px';
                    node.style.opacity = '0';
                    node.style.marginBottom = '0px';
                    node.style.paddingTop = '0px';
                    node.style.paddingBottom = '0px';
                    node.style.borderWidth = '0px';
                  });
                  window.setTimeout(() => node.remove(), 460);
                }, 1800);
              });
            </script>
            """;
    }
}
