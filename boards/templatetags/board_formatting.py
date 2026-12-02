import html
import re

from django import template
from django.utils.safestring import mark_safe


register = template.Library()


def _inline_markup(value):
    text = html.escape(str(value), quote=True)
    text = re.sub(r'`([^`\n]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', text)
    text = re.sub(r'~~(.+?)~~', r'<del>\1</del>', text)
    text = re.sub(
        r'\[([^\]\n]+)\]\((https?://[^\s)]+)\)',
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )
    return text


@register.filter
def board_inline_text(value):
    """Render safe inline formatting and line breaks for compact descriptions."""
    lines = str(value or '').splitlines()
    rendered_lines = []
    for line in lines:
        bullet = re.match(r'^\s*[-*]\s+(.+)$', line)
        numbered = re.match(r'^\s*(\d+)[.)]\s+(.+)$', line)
        if bullet:
            rendered_lines.append('• ' + _inline_markup(bullet.group(1)))
        elif numbered:
            rendered_lines.append(f'{numbered.group(1)}. ' + _inline_markup(numbered.group(2)))
        else:
            rendered_lines.append(_inline_markup(line))
    return mark_safe('<br>'.join(rendered_lines))


@register.filter
def board_rich_text(value):
    """Render a small Markdown-like subset without trusting stored HTML."""
    lines = str(value or '').splitlines()
    blocks = []
    paragraph = []
    list_type = None
    list_items = []

    def flush_paragraph():
        if paragraph:
            blocks.append('<p>' + '<br>'.join(_inline_markup(line) for line in paragraph) + '</p>')
            paragraph.clear()

    def flush_list():
        nonlocal list_type, list_items
        if list_items:
            items = ''.join(f'<li>{_inline_markup(item)}</li>' for item in list_items)
            blocks.append(f'<{list_type}>{items}</{list_type}>')
        list_type = None
        list_items = []

    for line in lines:
        bullet = re.match(r'^\s*[-*]\s+(.+)$', line)
        numbered = re.match(r'^\s*\d+[.)]\s+(.+)$', line)
        current_type = 'ul' if bullet else 'ol' if numbered else None
        if current_type:
            flush_paragraph()
            if list_type and list_type != current_type:
                flush_list()
            list_type = current_type
            list_items.append((bullet or numbered).group(1))
        else:
            flush_list()
            if line.strip():
                paragraph.append(line)
            else:
                flush_paragraph()
    flush_paragraph()
    flush_list()
    return mark_safe(''.join(blocks))
