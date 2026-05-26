from __future__ import annotations

import html

from ..config import CATEGORY_OPTIONS, MAX_COMMENT_LEN, MAX_POST_LEN, MAX_TITLE_LEN
from ..uploads import image_urls, upload_picker, upload_script
from ..utils import base_styles, category_label, flash_script, role_badge
from .shared import gallery_script, gallery_styles, lightbox_markup, lightbox_script, lightbox_styles, render_image_gallery, vote_controls, vote_script
from .template_engine import render_template


def render_post_page(current_user: dict, csrf_token: str, post: dict, comments: list[dict], notice: str = "", error: str = "") -> str:
    badge_class = "role-admin" if post["author_role"] == "admin" else "role-moderator" if post["author_role"] == "moderator" else ""
    status = [f'<span class="status-badge">{html.escape(category_label(post["category_slug"]))}</span>']
    if post["is_pinned"]:
        status.append('<span class="status-badge status-pinned">置顶</span>')
    if post["is_locked"]:
        status.append('<span class="status-badge status-locked">锁帖</span>')
    actions = []
    if post["can_edit"]:
        actions.append(f'<a class="nav-link" href="/posts/{post["id"]}/edit">编辑主题</a>')
    if post["can_manage"]:
        lock_text = "解锁" if post["is_locked"] else "锁帖"
        pin_text = "取消置顶" if post["is_pinned"] else "置顶"
        actions.append(f"""<form method="post" action="/posts/{post["id"]}/toggle-pin" class="inline-form"><input type="hidden" name="csrf_token" value="{csrf_token}"><button type="submit" class="ghost-btn mini-btn">{pin_text}</button></form>""")
        actions.append(f"""<form method="post" action="/posts/{post["id"]}/toggle-lock" class="inline-form"><input type="hidden" name="csrf_token" value="{csrf_token}"><button type="submit" class="ghost-btn mini-btn">{lock_text}</button></form>""")
    if post["can_delete"]:
        actions.append(f"""<form method="post" action="/posts/{post["id"]}/delete" class="inline-form"><input type="hidden" name="csrf_token" value="{csrf_token}"><button type="submit" class="danger-btn mini-btn">删除主题</button></form>""")

    comment_cards = []
    for comment in comments:
        role_class = "role-admin" if comment["author_role"] == "admin" else "role-moderator" if comment["author_role"] == "moderator" else ""
        comment_actions = []
        if comment["can_edit"]:
            comment_actions.append(f'<a class="inline-link" href="/comments/{comment["id"]}/edit?post_id={post["id"]}">编辑</a>')
        if comment["can_delete"]:
            comment_actions.append(f"""<form method="post" action="/comments/{comment["id"]}/delete" class="inline-form"><input type="hidden" name="csrf_token" value="{csrf_token}"><input type="hidden" name="post_id" value="{post["id"]}"><button type="submit" class="ghost-btn mini-btn">删除</button></form>""")
        image_html = render_image_gallery(
            image_urls(comment.get("image_paths_list", [])),
            "回复图片",
            "comment-image-wrap",
            "comment-image",
            "comment-image-frame",
        )
        comment_cards.append(
            f"""<article class="comment-card">
              <div class="comment-head">
                <div>
                  <strong>{html.escape(comment["author_name"])}</strong>
                  <span class="role-badge {role_class}">{html.escape(role_badge(comment["author_role"]))}</span>
                </div>
                <div class="meta">{html.escape(comment["created_at"])}{' · 已编辑' if comment['updated_at'] else ''}</div>
              </div>
              <p class="comment-body">{html.escape(comment["body"]).replace(chr(10), "<br>")}</p>
              {image_html}
              <div class="comment-actions">
                <div class="comment-actions-main">{''.join(comment_actions)}</div>
                {vote_controls("comment", comment["id"], csrf_token, comment["upvotes"], comment["downvotes"], comment["current_vote"], f"/posts/{post['id']}")}
              </div>
            </article>"""
        )

    post_image_html = render_image_gallery(image_urls(post.get("image_paths_list", [])), "帖子图片", "post-image-wrap", "post-image", "post-image-frame")
    comment_form = (
        f"""<section class="composer">
          <h2>写下回复</h2>
          <form method="post" action="/comments" enctype="multipart/form-data">
            <input type="hidden" name="csrf_token" value="{csrf_token}">
            <input type="hidden" name="post_id" value="{post["id"]}">
            <textarea name="body" maxlength="{MAX_COMMENT_LEN}" rows="5" placeholder="以 {html.escape(current_user['nickname'])} 的身份回复"></textarea>
            <label>图片</label>
            {upload_picker("comment-image-upload", "添加图片")}
            <button type="submit">发布回复</button>
          </form>
        </section>"""
        if not post["is_locked"]
        else '<section class="composer"><h2>写下回复</h2><div class="flash warn" style="margin-top:12px;">这个主题暂时关闭了新的回复。</div></section>'
    )
    return render_template(
        "post.html",
        page_title=post["title"],
        post=post,
        notice=notice,
        error=error,
        badge_class=badge_class,
        author_role_label=role_badge(post["author_role"]),
        status_html="".join(status),
        actions_html="".join(actions),
        post_body_html=html.escape(post["body"]).replace(chr(10), "<br>"),
        post_image_html=post_image_html,
        post_vote_html=vote_controls("post", post["id"], csrf_token, post["upvotes"], post["downvotes"], post["current_vote"], f"/posts/{post['id']}"),
        comment_cards_html="".join(comment_cards) or '<article class="comment-card"><p>还没有回复，欢迎留下第一条回应。</p></article>',
        comment_form_html=comment_form,
        lightbox_markup_html=lightbox_markup(),
        upload_script_html=upload_script(),
        vote_script_html=vote_script(),
        gallery_script_html=gallery_script(),
        lightbox_script_html=lightbox_script(),
        flash_script_html=flash_script(),
        gallery_styles_html=gallery_styles(),
        lightbox_styles=lightbox_styles(),
    )


def render_post_form_page(current_user: dict, csrf_token: str, mode: str, action: str, values: dict, notice: str = "", error: str = "") -> str:
    category_options = "".join(
        f'<option value="{slug}"{" selected" if values.get("category_slug", "general") == slug else ""}>{html.escape(label)}</option>'
        for slug, label in CATEGORY_OPTIONS
    )
    current_images = values.get("image_paths_list") or ([values["image_path"]] if values.get("image_path") else [])
    current_image = ""
    if current_images:
        current_image = f"""
        <div style="margin-top: 14px;">
          <div class="meta" style="margin-bottom: 10px;">当前图片 {len(current_images)} 张</div>
          {render_image_gallery(image_urls(current_images), "当前帖子图片", "post-image-wrap", "post-image", "post-image-frame")}
        </div>"""
    title = "编辑主题" if mode == "edit" else "发布主题"
    return render_template(
        "post_form.html",
        title=title,
        current_user=current_user,
        csrf_token=csrf_token,
        action=action,
        notice=notice,
        error=error,
        category_options_html=category_options,
        max_title_len=MAX_TITLE_LEN,
        max_post_len=MAX_POST_LEN,
        values=values,
        upload_picker_html=upload_picker("post-form-image-upload", "添加图片"),
        current_image_html=current_image,
        submit_text="保存更新" if mode == "edit" else "发布主题",
        upload_script_html=upload_script(),
        gallery_styles_html=gallery_styles(),
        gallery_script_html=gallery_script(),
        lightbox_markup_html=lightbox_markup(),
        lightbox_styles_html=lightbox_styles(),
        lightbox_script_html=lightbox_script(),
        flash_script_html=flash_script(),
    )


def render_comment_edit_page(current_user: dict, csrf_token: str, comment: dict, post_id: int, notice: str = "", error: str = "") -> str:
    current_images = comment.get("image_paths_list") or ([comment["image_path"]] if comment.get("image_path") else [])
    current_image = ""
    if current_images:
        current_image = f"""
        <div style="margin-top: 14px;">
          <div class="meta" style="margin-bottom: 10px;">当前图片 {len(current_images)} 张</div>
          {render_image_gallery(image_urls(current_images), "当前回复图片", "comment-image-wrap", "comment-image", "comment-image-frame")}
        </div>"""
    return render_template(
        "comment_edit.html",
        current_user=current_user,
        csrf_token=csrf_token,
        comment=comment,
        post_id=post_id,
        notice=notice,
        error=error,
        max_comment_len=MAX_COMMENT_LEN,
        upload_picker_html=upload_picker("comment-form-image-upload", "添加图片"),
        current_image_html=current_image,
        upload_script_html=upload_script(),
        gallery_styles_html=gallery_styles(),
        gallery_script_html=gallery_script(),
        lightbox_markup_html=lightbox_markup(),
        lightbox_styles_html=lightbox_styles(),
        lightbox_script_html=lightbox_script(),
        flash_script_html=flash_script(),
    )
