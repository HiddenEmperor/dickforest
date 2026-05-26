from __future__ import annotations

import html

from ..config import CATEGORY_OPTIONS, MAX_POST_LEN, MAX_TITLE_LEN
from ..uploads import image_urls, upload_picker, upload_script
from ..utils import base_styles, category_label, flash_script, page_url, role_badge
from .shared import gallery_script, gallery_styles, lightbox_markup, lightbox_script, lightbox_styles, render_image_gallery, vote_controls, vote_script
from .template_engine import render_template


def render_forum_page(current_user: dict, csrf_token: str, posts: list[dict], recent_replies: list[dict], page: int, total_pages: int, total_posts: int, category: str, notice: str = "", error: str = "") -> str:
    total_comments = sum(post["comment_count"] for post in posts)
    category_nav = ['<a class="category-link{}" href="/">{}</a>'.format(" active" if category == "all" else "", "全部")]
    for slug, label in CATEGORY_OPTIONS:
        active = " active" if category == slug else ""
        category_nav.append(f'<a class="category-link{active}" href="/?category={slug}">{html.escape(label)}</a>')

    def post_image_block(post: dict) -> str:
        return render_image_gallery(image_urls(post.get("image_paths_list", [])), "帖子图片", "post-image-wrap", "post-image", "post-image-frame")

    post_cards = []
    for post in posts:
        badges = [f'<span class="status-badge">{html.escape(category_label(post["category_slug"]))}</span>']
        if post["is_pinned"]:
            badges.append('<span class="status-badge status-pinned">置顶</span>')
        if post["is_locked"]:
            badges.append('<span class="status-badge status-locked">锁帖</span>')
        actions = []
        if post["can_edit"]:
            actions.append(f'<a class="inline-link" href="/posts/{post["id"]}/edit">编辑</a>')
        if post["can_delete"]:
            actions.append(
                f"""<form method="post" action="/posts/{post["id"]}/delete" class="inline-form">
                  <input type="hidden" name="csrf_token" value="{csrf_token}">
                  <button type="submit" class="mini-btn ghost-btn">删除</button>
                </form>"""
            )
        post_cards.append(
            f"""<article class="post-card">
              <div class="post-head">
                <div>
                  <div class="badge-row">{''.join(badges)}</div>
                  <h2><a class="post-link" href="/posts/{post["id"]}">{html.escape(post["title"])}</a></h2>
                  <div class="post-author">
                    <strong>{html.escape(post["author_name"])}</strong>
                    <span class="role-badge {'role-admin' if post['author_role'] == 'admin' else 'role-moderator' if post['author_role'] == 'moderator' else ''}">{html.escape(role_badge(post["author_role"]))}</span>
                  </div>
                </div>
                <div class="post-aside">
                  <div class="meta">{html.escape(post["created_at"])}</div>
                  <div class="counter">{post["comment_count"]} 条回复</div>
                </div>
              </div>
              <p class="post-body">{html.escape(post["body_preview"]).replace(chr(10), "<br>")}</p>
              {post_image_block(post)}
              <div class="post-footer">
                <div class="post-footer-main">
                  <a class="inline-link" href="/posts/{post["id"]}">查看详情</a>
                  {''.join(actions)}
                </div>
                {vote_controls("post", post["id"], csrf_token, post["upvotes"], post["downvotes"], post["current_vote"], page_url(page, category))}
              </div>
            </article>"""
        )

    pagination = []
    if total_pages > 1:
        prev_page = page - 1 if page > 1 else 1
        next_page = page + 1 if page < total_pages else total_pages
        pagination.append(f'<a class="nav-link" href="{page_url(1, category)}">首页</a>')
        pagination.append(f'<a class="nav-link" href="{page_url(prev_page, category)}">上一页</a>')
        pagination.append(f'<span class="meta">第 {page} / {total_pages} 页</span>')
        pagination.append(f'<a class="nav-link" href="{page_url(next_page, category)}">下一页</a>')
        pagination.append(f'<a class="nav-link" href="{page_url(total_pages, category)}">尾页</a>')

    category_select = "".join(
        f'<option value="{slug}"{" selected" if slug == category else ""}>{html.escape(label)}</option>'
        for slug, label in CATEGORY_OPTIONS
    )
    recent_reply_cards = []
    for reply in recent_replies:
        reply_body = reply["body"][:56] + "..." if len(reply["body"]) > 56 else reply["body"]
        reply_excerpt = reply_body if reply_body else "发布了一张图片回复"
        recent_reply_cards.append(
            f"""<article class="reply-card">
              <div class="reply-card-head">
                <strong>{html.escape(reply["author_name"])}</strong>
                <span class="meta">{html.escape(reply["created_at"])}</span>
              </div>
              <div class="reply-topic">{html.escape(reply["post_title"])}</div>
              <p class="reply-excerpt">{html.escape(reply_excerpt)}</p>
              <a class="inline-link reply-link" href="/posts/{reply["post_id"]}">查看主题</a>
            </article>"""
        )
    recent_replies_html = "".join(recent_reply_cards) or '<article class="reply-card"><p>最近还没有新的回复。</p></article>'
    return render_template(
        "forum.html",
        current_user=current_user,
        csrf_token=csrf_token,
        notice=notice,
        error=error,
        total_posts=total_posts,
        total_comments=total_comments,
        page=page,
        total_pages=max(total_pages, 1),
        current_role_label=role_badge(current_user["role"]),
        category_nav_html="".join(category_nav),
        post_cards_html="".join(post_cards) or '<section class="post-card"><p>这个分类下还没有主题，成为第一个发言的人吧。</p></section>',
        pagination_html="".join(pagination),
        recent_replies_html=recent_replies_html,
        category_select_html=category_select,
        upload_picker_html=upload_picker("post-image-upload", "添加图片"),
        lightbox_markup_html=lightbox_markup(),
        upload_script_html=upload_script(),
        vote_script_html=vote_script(),
        gallery_script_html=gallery_script(),
        lightbox_script_html=lightbox_script(),
        flash_script_html=flash_script(),
        gallery_styles_html=gallery_styles(),
        lightbox_styles=lightbox_styles(),
        show_admin_link=current_user["role"] == "admin",
        max_title_len=MAX_TITLE_LEN,
        max_post_len=MAX_POST_LEN,
    )
