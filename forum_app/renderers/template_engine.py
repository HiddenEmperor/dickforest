from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..utils import base_styles, editor_page_styles, management_page_styles

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


@lru_cache(maxsize=1)
def get_template_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["base_styles"] = base_styles
    env.globals["editor_page_styles"] = editor_page_styles
    env.globals["management_page_styles"] = management_page_styles
    return env


def render_template(template_name: str, **context) -> str:
    return get_template_env().get_template(template_name).render(**context)
