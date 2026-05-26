from __future__ import annotations

import html
import json

from .template_engine import render_template
from ..utils import base_styles


def auth_shell(title: str, subtitle: str, login_active: str, register_active: str, body_html: str, flash_script_html: str = "") -> str:
    return render_template(
        "auth_shell.html",
        title=title,
        subtitle=subtitle,
        login_active=login_active,
        register_active=register_active,
        body_html=body_html,
        flash_script_html=flash_script_html,
    )


def vote_controls(target_type: str, target_id: int, csrf_token: str, upvotes: int, downvotes: int, current_vote: int, next_path: str) -> str:
    up_active = " active" if current_vote == 1 else ""
    down_active = " active down" if current_vote == -1 else " down"
    up_icon = """
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M9 21H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h4v11Zm2-11 3-7c.2-.6.8-1 1.5-1H16a2 2 0 0 1 2 2v4h2.8c1.3 0 2.2 1.3 1.8 2.5l-2.1 7A2 2 0 0 1 18.6 19H11V10Z" fill="currentColor"/>
    </svg>
    """
    down_icon = """
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M15 3h4a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-4V3Zm-2 11-3 7c-.2.6-.8 1-1.5 1H8a2 2 0 0 1-2-2v-4H3.2C1.9 16 .9 14.7 1.3 13.5l2.1-7A2 2 0 0 1 5.4 5H13v9Z" fill="currentColor"/>
    </svg>
    """
    return f"""
    <div class="vote-controls" data-vote-controls>
      <form method="post" action="/{target_type}s/{target_id}/vote" class="inline-form vote-form">
        <input type="hidden" name="csrf_token" value="{csrf_token}">
        <input type="hidden" name="vote" value="1">
        <input type="hidden" name="next" value="{html.escape(next_path)}">
        <button type="submit" class="vote-btn{up_active}" aria-label="点赞" data-vote-button="up">
          <span class="vote-icon">{up_icon}</span>
          <span class="vote-count" data-vote-count="up">{upvotes}</span>
        </button>
      </form>
      <form method="post" action="/{target_type}s/{target_id}/vote" class="inline-form vote-form">
        <input type="hidden" name="csrf_token" value="{csrf_token}">
        <input type="hidden" name="vote" value="-1">
        <input type="hidden" name="next" value="{html.escape(next_path)}">
        <button type="submit" class="vote-btn{down_active}" aria-label="拉踩" data-vote-button="down">
          <span class="vote-icon">{down_icon}</span>
          <span class="vote-count" data-vote-count="down">{downvotes}</span>
        </button>
      </form>
    </div>
    """


def vote_script() -> str:
    return """
  <script>
    (() => {
      function updateVoteControls(controls, payload) {
        if (!controls || !payload) return;
        const upButton = controls.querySelector('[data-vote-button="up"]');
        const downButton = controls.querySelector('[data-vote-button="down"]');
        const upCount = controls.querySelector('[data-vote-count="up"]');
        const downCount = controls.querySelector('[data-vote-count="down"]');
        if (upCount) upCount.textContent = String(payload.upvotes ?? 0);
        if (downCount) downCount.textContent = String(payload.downvotes ?? 0);
        if (upButton) upButton.classList.toggle('active', payload.current_vote === 1);
        if (downButton) downButton.classList.toggle('active', payload.current_vote === -1);
      }

      document.querySelectorAll('.vote-form').forEach((form) => {
        form.addEventListener('submit', async (event) => {
          event.preventDefault();
          const controls = form.closest('[data-vote-controls]');
          const button = form.querySelector('button[type="submit"]');
          if (!controls || !button) return;
          const formData = new FormData(form);
          const body = new URLSearchParams();
          for (const [key, value] of formData.entries()) body.append(key, value);
          const previousDisabled = button.disabled;
          button.disabled = true;
          try {
            const response = await fetch(form.action, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
                'Accept': 'application/json',
                'X-Requested-With': 'fetch',
              },
              body: body.toString(),
              credentials: 'same-origin',
            });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const payload = await response.json();
            updateVoteControls(controls, payload);
          } catch (error) {
            form.submit();
          } finally {
            button.disabled = previousDisabled;
          }
        });
      });
    })();
  </script>
    """


def gallery_styles() -> str:
    return """
    .image-gallery {
      position: relative;
      margin-top: 16px;
    }
    .image-gallery-frame {
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      border-radius: 18px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.75);
      padding: 12px 52px;
    }
    .image-gallery-track {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .image-gallery .image-lightbox-trigger {
      width: 100%;
      padding: 0;
      min-height: 0;
      border: 0;
      background: transparent;
      color: inherit;
    }
    .image-gallery-image {
      display: block;
      width: 100%;
      height: 100%;
      object-fit: contain;
      object-position: center;
      border-radius: 14px;
      background: transparent;
    }
    .image-gallery-nav {
      position: absolute;
      top: 50%;
      transform: translateY(-50%);
      width: 38px;
      min-width: 38px;
      min-height: 38px;
      padding: 0;
      border-radius: 999px;
      background: rgba(255,255,255,0.92);
      color: var(--ink);
      border: 1px solid var(--line);
      z-index: 2;
    }
    .image-gallery-prev { left: 10px; }
    .image-gallery-next { right: 10px; }
    .image-gallery-meta {
      margin-top: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      color: var(--muted);
      font-size: 13px;
    }
    .image-gallery-dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: rgba(107, 114, 128, 0.25);
    }
    .image-gallery-dot.active {
      background: var(--accent);
    }
    """


def render_image_gallery(image_urls: list[str], alt_prefix: str, wrapper_class: str, image_class: str, height_class: str = "") -> str:
    urls = [url for url in image_urls if url]
    if not urls:
        return ""
    current_url = html.escape(urls[0])
    urls_json = html.escape(json.dumps(urls, ensure_ascii=False))
    dots = "".join(
        f'<span class="image-gallery-dot{" active" if index == 0 else ""}" data-gallery-dot="{index}"></span>'
        for index in range(len(urls))
    )
    nav = ""
    if len(urls) > 1:
        nav = """
        <button type="button" class="image-gallery-nav image-gallery-prev" data-gallery-prev aria-label="查看上一张">‹</button>
        <button type="button" class="image-gallery-nav image-gallery-next" data-gallery-next aria-label="查看下一张">›</button>
        """
    return f"""
    <div class="image-gallery {wrapper_class}" data-image-gallery data-gallery-images='{urls_json}'>
      <div class="image-gallery-frame {height_class}">
        {nav}
        <div class="image-gallery-track">
          <button type="button" class="image-lightbox-trigger" data-gallery-open>
            <img class="{image_class} image-gallery-image" src="{current_url}" alt="{html.escape(alt_prefix)} 1" loading="lazy" data-gallery-image>
          </button>
        </div>
      </div>
      <div class="image-gallery-meta">
        <span data-gallery-counter>1 / {len(urls)}</span>
        <div class="image-gallery-dots">{dots}</div>
      </div>
    </div>
    """


def gallery_script() -> str:
    return """
  <script>
    (() => {
      function normalizeIndex(index, total) {
        if (!total) return 0;
        if (index < 0) return total - 1;
        if (index >= total) return 0;
        return index;
      }

      function updateGallery(gallery, nextIndex) {
        const raw = gallery.dataset.galleryImages || '[]';
        let images = [];
        try {
          images = JSON.parse(raw);
        } catch (error) {
          images = [];
        }
        if (!Array.isArray(images) || !images.length) return;
        const index = normalizeIndex(nextIndex, images.length);
        gallery.dataset.galleryIndex = String(index);
        const image = gallery.querySelector('[data-gallery-image]');
        const counter = gallery.querySelector('[data-gallery-counter]');
        const dots = gallery.querySelectorAll('[data-gallery-dot]');
        if (image) {
          image.src = images[index];
          image.alt = `图片 ${index + 1}`;
        }
        if (counter) counter.textContent = `${index + 1} / ${images.length}`;
        dots.forEach((dot, dotIndex) => dot.classList.toggle('active', dotIndex === index));
      }

      document.querySelectorAll('[data-image-gallery]').forEach((gallery) => {
        updateGallery(gallery, Number(gallery.dataset.galleryIndex || 0));

        const prevButton = gallery.querySelector('[data-gallery-prev]');
        const nextButton = gallery.querySelector('[data-gallery-next]');
        const openButton = gallery.querySelector('[data-gallery-open]');
        const dots = gallery.querySelectorAll('[data-gallery-dot]');

        if (prevButton) {
          prevButton.addEventListener('click', (event) => {
            event.preventDefault();
            event.stopPropagation();
            updateGallery(gallery, Number(gallery.dataset.galleryIndex || 0) - 1);
          });
        }
        if (nextButton) {
          nextButton.addEventListener('click', (event) => {
            event.preventDefault();
            event.stopPropagation();
            updateGallery(gallery, Number(gallery.dataset.galleryIndex || 0) + 1);
          });
        }
        dots.forEach((dot) => {
          dot.addEventListener('click', () => updateGallery(gallery, Number(dot.dataset.galleryDot || 0)));
        });
        if (openButton) {
          openButton.addEventListener('click', () => {
            const raw = gallery.dataset.galleryImages || '[]';
            let images = [];
            try {
              images = JSON.parse(raw);
            } catch (error) {
              images = [];
            }
            const currentIndex = Number(gallery.dataset.galleryIndex || 0);
            const currentImage = images[currentIndex] || images[0] || '';
            if (currentImage) {
              openButton.dataset.lightboxSrc = currentImage;
            }
          });
        }
      });
    })();
  </script>
    """


def lightbox_styles() -> str:
    return """
    .image-lightbox-trigger {
      width: 100%;
      cursor: zoom-in;
    }
    .image-lightbox {
      position: fixed;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      background: rgba(17, 24, 39, 0.78);
      backdrop-filter: blur(8px);
      z-index: 9999;
    }
    .image-lightbox[hidden] { display: none; }
    .image-lightbox-frame {
      position: relative;
      width: min(96vw, 1200px);
      max-height: 92vh;
      padding: 18px;
      border-radius: 24px;
      background: rgba(255, 251, 245, 0.98);
      border: 1px solid rgba(216,195,172,0.8);
      box-shadow: 0 24px 72px rgba(0,0,0,0.28);
    }
    .image-lightbox-close {
      position: absolute;
      top: 12px;
      right: 12px;
      width: 44px;
      min-width: 44px;
      min-height: 44px;
      padding: 0;
      border-radius: 999px;
      background: rgba(255,255,255,0.92);
      color: var(--ink);
      border: 1px solid var(--line);
    }
    .image-lightbox-image {
      display: block;
      width: 100%;
      max-height: calc(92vh - 36px);
      object-fit: contain;
      object-position: center;
      border-radius: 18px;
      background: rgba(255,255,255,0.86);
    }
    """


def lightbox_markup() -> str:
    return """
  <div class="image-lightbox" data-image-lightbox hidden>
    <div class="image-lightbox-frame">
      <button type="button" class="image-lightbox-close" data-image-lightbox-close aria-label="关闭图片预览">×</button>
      <img class="image-lightbox-image" data-image-lightbox-image alt="">
    </div>
  </div>
    """


def lightbox_script() -> str:
    return """
  <script>
    (() => {
      const lightbox = document.querySelector('[data-image-lightbox]');
      const lightboxImage = document.querySelector('[data-image-lightbox-image]');
      const closeButton = document.querySelector('[data-image-lightbox-close]');
      if (!lightbox || !lightboxImage || !closeButton) return;

      function closeLightbox() {
        lightbox.hidden = true;
        lightboxImage.removeAttribute('src');
        lightboxImage.alt = '';
        document.body.style.overflow = '';
      }

      function openLightbox(src, alt) {
        if (!src) return;
        lightboxImage.src = src;
        lightboxImage.alt = alt || '';
        lightbox.hidden = false;
        document.body.style.overflow = 'hidden';
      }

      document.querySelectorAll('.image-lightbox-trigger').forEach((trigger) => {
        trigger.addEventListener('click', () => {
          openLightbox(trigger.dataset.lightboxSrc || '', trigger.dataset.lightboxAlt || '');
        });
      });

      closeButton.addEventListener('click', closeLightbox);
      lightbox.addEventListener('click', (event) => {
        if (event.target === lightbox) closeLightbox();
      });
      document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && !lightbox.hidden) closeLightbox();
      });
    })();
  </script>
    """
