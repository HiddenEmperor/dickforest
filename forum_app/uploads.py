from __future__ import annotations

import html
import imghdr
import json
import uuid
from base64 import b64decode
from binascii import Error as BinasciiError
from pathlib import Path
from urllib.parse import quote

from .config import MAX_UPLOAD_SIZE, UPLOAD_DIR
from .utils import utc_now


def parse_image_paths(raw_paths: str | list[str] | None, fallback: str = "") -> list[str]:
    if isinstance(raw_paths, list):
        cleaned = [str(item).strip() for item in raw_paths if str(item).strip()]
        return cleaned or ([fallback] if fallback else [])
    text = (raw_paths or "").strip()
    if text:
        try:
            decoded = json.loads(text)
        except json.JSONDecodeError:
            decoded = None
        if isinstance(decoded, list):
            cleaned = [str(item).strip() for item in decoded if str(item).strip()]
            return cleaned or ([fallback] if fallback else [])
    if fallback:
        return [fallback]
    return []


def serialize_image_paths(paths: list[str]) -> str:
    return json.dumps([path for path in paths if path], ensure_ascii=False)


def primary_image_path(paths: list[str]) -> str:
    return paths[0] if paths else ""


def image_url(image_path: str) -> str:
    if not image_path:
        return ""
    return "/uploads/" + "/".join(quote(part, safe="") for part in Path(image_path).parts if part not in {"", "."})


def image_urls(paths: list[str]) -> list[str]:
    return [image_url(path) for path in paths if path]


def remove_upload(image_path: str) -> None:
    if not image_path:
        return
    target = (UPLOAD_DIR / image_path).resolve()
    root = UPLOAD_DIR.resolve()
    if not target.is_relative_to(root):
        return
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass


def remove_uploads(image_paths: list[str]) -> None:
    for image_path in image_paths:
        remove_upload(image_path)


def build_upload_path(scope: str, suffix: str) -> str:
    day = utc_now().split()[0].split("-")
    date_path = "/".join(day)
    return f"{scope}/{date_path}/{uuid.uuid4().hex}{suffix}"


def upload_picker(input_id: str, text: str = "添加图片") -> str:
    return f"""
    <div class="upload-picker" tabindex="0">
      <input id="{input_id}" class="upload-input" type="file" name="image" accept="image/*" multiple>
      <input type="hidden" name="image_data_list" data-upload-data-list>
      <input type="hidden" name="image_name_list" data-upload-name-list>
      <label for="{input_id}" class="upload-label">
        <span class="upload-plus">+</span>
        <span>{html.escape(text)}</span>
      </label>
      <div class="upload-helper">点击添加多张图片，或聚焦此区域后按 Ctrl+V 粘贴图片。发布后可在图片区域左右切换查看。</div>
      <div class="upload-status" data-upload-status>未选择图片</div>
      <div class="upload-preview" data-upload-preview hidden>
        <div class="upload-preview-frame upload-preview-grid" data-upload-preview-grid>
          <div class="upload-preview-title">上传预览</div>
        </div>
        <button type="button" class="ghost-btn mini-btn upload-clear" data-upload-clear>清除已选图片</button>
      </div>
    </div>
    """

def upload_script() -> str:
    return """
  <script>
    (() => {
      function parseJson(value) {
        if (!value) return [];
        try {
          const parsed = JSON.parse(value);
          return Array.isArray(parsed) ? parsed : [];
        } catch (error) {
          return [];
        }
      }

      function syncHiddenFields(picker, entries) {
        const hiddenDataList = picker.querySelector('[data-upload-data-list]');
        const hiddenNameList = picker.querySelector('[data-upload-name-list]');
        if (hiddenDataList) hiddenDataList.value = JSON.stringify(entries.map((entry) => entry.data || ''));
        if (hiddenNameList) hiddenNameList.value = JSON.stringify(entries.map((entry) => entry.name || 'clipboard-image.png'));
      }

      function clearPreview(preview, previewGrid) {
        preview.hidden = true;
        previewGrid.innerHTML = '<div class="upload-preview-title">上传预览</div>';
      }

      function showPreview(preview, previewGrid, entries) {
        previewGrid.innerHTML = '<div class="upload-preview-title">上传预览</div>';
        entries.forEach((entry, index) => {
          const item = document.createElement('div');
          item.className = 'upload-preview-item';
          item.innerHTML = `
            <img class="upload-preview-image" src="${entry.data}" alt="上传预览 ${index + 1}">
            <div class="upload-preview-badge">第 ${index + 1} 张</div>
          `;
          previewGrid.appendChild(item);
        });
        preview.hidden = false;
      }

      function updateStatus(input) {
        const picker = input.closest('.upload-picker');
        if (!picker) return;
        const status = picker.querySelector('[data-upload-status]');
        const preview = picker.querySelector('[data-upload-preview]');
        const previewGrid = picker.querySelector('[data-upload-preview-grid]');
        const hiddenDataList = picker.querySelector('[data-upload-data-list]');
        const hiddenNameList = picker.querySelector('[data-upload-name-list]');
        if (!status) return;
        const files = Array.from(input.files || []).filter((file) => file.type.startsWith('image/'));
        const pastedDataList = parseJson(hiddenDataList && hiddenDataList.value);
        const pastedNameList = parseJson(hiddenNameList && hiddenNameList.value);
        const sourceEntries = [];
        if (files.length) {
          files.forEach((file) => sourceEntries.push({ name: file.name, file }));
        } else {
          pastedDataList.forEach((data, index) => {
            sourceEntries.push({ name: pastedNameList[index] || `clipboard-image-${index + 1}.png`, data });
          });
        }
        const count = sourceEntries.length;
        status.textContent = count ? `已选择 ${count} 张图片` : '未选择图片';
        if (!preview || !previewGrid) return;
        if (!count) {
          clearPreview(preview, previewGrid);
          return;
        }
        if (!files.length) {
          showPreview(preview, previewGrid, sourceEntries);
          return;
        }
        const pending = files.map((file) => new Promise((resolve) => {
          const reader = new FileReader();
          reader.onload = () => resolve({ name: file.name, data: typeof reader.result === 'string' ? reader.result : '' });
          reader.readAsDataURL(file);
        }));
        Promise.all(pending).then((entries) => {
          syncHiddenFields(picker, entries);
          showPreview(preview, previewGrid, entries);
        });
      }

      function assignFiles(input, incomingFiles) {
        const nextFiles = (incomingFiles || []).filter((file) => file && file.type && file.type.startsWith('image/'));
        if (!nextFiles.length) return false;
        try {
          const dt = new DataTransfer();
          Array.from(input.files || []).forEach((file) => dt.items.add(file));
          nextFiles.forEach((file) => dt.items.add(file));
          input.files = dt.files;
          updateStatus(input);
          return true;
        } catch (error) {
          return false;
        }
      }

      function assignPastedData(input, files) {
        const picker = input.closest('.upload-picker');
        if (!picker || !files.length) return false;
        const hiddenDataList = picker.querySelector('[data-upload-data-list]');
        const hiddenNameList = picker.querySelector('[data-upload-name-list]');
        const preview = picker.querySelector('[data-upload-preview]');
        const previewGrid = picker.querySelector('[data-upload-preview-grid]');
        const status = picker.querySelector('[data-upload-status]');
        if (!hiddenDataList || !hiddenNameList || !preview || !previewGrid || !status) return false;
        const previousData = parseJson(hiddenDataList.value);
        const previousNames = parseJson(hiddenNameList.value);
        Promise.all(files.map((file, index) => new Promise((resolve) => {
          const reader = new FileReader();
          reader.onload = () => resolve({
            data: typeof reader.result === 'string' ? reader.result : '',
            name: file.name || `clipboard-image-${previousNames.length + index + 1}.png`
          });
          reader.readAsDataURL(file);
        }))).then((entries) => {
          const merged = previousData.map((data, index) => ({ data, name: previousNames[index] || `clipboard-image-${index + 1}.png` })).concat(entries);
          input.value = '';
          syncHiddenFields(picker, merged);
          showPreview(preview, previewGrid, merged);
          status.textContent = `已选择 ${merged.length} 张图片`;
        });
        return true;
      }

      function imagesFromClipboard(event) {
        const items = event.clipboardData && event.clipboardData.items;
        if (!items) return [];
        const files = [];
        for (const item of items) {
          if (item.kind === 'file' && item.type.startsWith('image/')) {
            const file = item.getAsFile();
            if (file) files.push(file);
          }
        }
        return files;
      }

      function nearestUploadInput(node) {
        const scope = node && node.closest ? node.closest('form, .upload-picker, .composer, .panel') : null;
        if (scope) {
          const scopedInput = scope.querySelector('.upload-input');
          if (scopedInput) return scopedInput;
        }
        return document.querySelector('.upload-input');
      }

      document.querySelectorAll('.upload-input').forEach((input) => {
        input.addEventListener('change', () => updateStatus(input));
        updateStatus(input);
      });

      document.querySelectorAll('[data-upload-clear]').forEach((button) => {
        button.addEventListener('click', () => {
          const picker = button.closest('.upload-picker');
          const input = picker && picker.querySelector('.upload-input');
          const hiddenDataList = picker && picker.querySelector('[data-upload-data-list]');
          const hiddenNameList = picker && picker.querySelector('[data-upload-name-list]');
          if (!input) return;
          input.value = '';
          if (hiddenDataList) hiddenDataList.value = '';
          if (hiddenNameList) hiddenNameList.value = '';
          updateStatus(input);
        });
      });

      document.querySelectorAll('.upload-picker').forEach((picker) => {
        picker.addEventListener('click', () => picker.focus());
        picker.addEventListener('paste', (event) => {
          const files = imagesFromClipboard(event);
          if (!files.length) return;
          const input = picker.querySelector('.upload-input');
          if (!input) return;
          event.preventDefault();
          if (!assignFiles(input, files)) {
            assignPastedData(input, files);
          }
        });
      });

      document.addEventListener('paste', (event) => {
        const files = imagesFromClipboard(event);
        if (!files.length) return;
        const input = nearestUploadInput(document.activeElement || event.target);
        if (!input) return;
        event.preventDefault();
        if (!assignFiles(input, files)) {
          assignPastedData(input, files);
        }
      });
    })();
  </script>
    """
