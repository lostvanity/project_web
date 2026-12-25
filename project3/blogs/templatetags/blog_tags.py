"""Template filters that turn the plain text stored in a BlogPost into HTML.

The posts in this blog are written as plain text, so the rendering rules live
here rather than in the template. A tiny markup is supported:

    ## Heading          ->  <h2>
    ### Subheading      ->  <h3>
    - list item         ->  grouped into <ul>
    > quote             ->  <blockquote>
    | Key | Value |     ->  a two-column facts table
    **bold**            ->  <strong>
    `code`              ->  <code>

Everything is escaped before any tag is added, so post text can never inject
HTML into the page.
"""
import re

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

INLINE_CODE = re.compile(r'`([^`]+)`')
BOLD = re.compile(r'\*\*(.+?)\*\*')


def _inline(text):
    """Escape, then apply the inline marks."""
    text = escape(text)
    text = INLINE_CODE.sub(r'<code>\1</code>', text)
    text = BOLD.sub(r'<strong>\1</strong>', text)
    return text


def _is_row(line):
    """A facts-table row looks like: | Label | Value |"""
    stripped = line.strip()
    return stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 3


def _row_cells(line):
    parts = line.strip().strip('|').split('|')
    return [p.strip() for p in parts]


def _is_separator(cells):
    """The |---|---| divider row: every cell is dashes and colons only."""
    return bool(cells) and all(
        c and set(c) <= set('-: ') for c in cells
    )


@register.filter(name='render_post')
def render_post(text):
    """Render the post body as safe HTML."""
    lines = (text or '').splitlines()
    out = []
    list_items = []
    table_rows = []
    in_table = False

    def flush_list():
        if list_items:
            out.append('<ul>' + ''.join(list_items) + '</ul>')
            list_items.clear()

    def flush_table():
        if table_rows:
            body = table_rows[1:] if len(table_rows) > 1 else []
            parts = ['<div class="project-facts"><table><tbody>']
            for row in table_rows[:1] + body:
                if len(row) >= 2:
                    parts.append(
                        f'<tr><th>{_inline(row[0])}</th><td>{_inline(row[1])}</td></tr>'
                    )
            parts.append('</tbody></table></div>')
            out.append(''.join(parts))
            table_rows.clear()

    for raw in lines:
        line = raw.rstrip()

        if not line.strip():
            flush_list()
            flush_table()
            in_table = False
            continue

        # ---- facts table ----
        if _is_row(line):
            cells = _row_cells(line)
            if _is_separator(cells):
                continue  # the |---|---| divider row
            flush_list()
            table_rows.append(cells)
            in_table = True
            continue
        if in_table:
            flush_table()
            in_table = False

        # ---- headings ----
        if line.startswith('### '):
            flush_list()
            out.append(f'<h3>{_inline(line[4:])}</h3>')
            continue
        if line.startswith('## '):
            flush_list()
            out.append(f'<h2>{_inline(line[3:])}</h2>')
            continue

        # ---- quote ----
        if line.startswith('> '):
            flush_list()
            out.append(f'<blockquote><p>{_inline(line[2:])}</p></blockquote>')
            continue

        # ---- list item ----
        if line.startswith('- '):
            list_items.append(f'<li>{_inline(line[2:])}</li>')
            continue

        flush_list()
        out.append(f'<p>{_inline(line)}</p>')

    flush_list()
    flush_table()

    return mark_safe(''.join(out))


@register.filter(name='excerpt')
def excerpt(text, words=32):
    """A plain-text summary, used on the homepage.

    Markup lines (headings, quotes, table rows) are skipped, and the inline
    marks are stripped, so the summary reads as prose.
    """
    lines = []
    for line in (text or '').splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(('#', '>', '|', '- ')):
            continue
        lines.append(stripped)
    clean = ' '.join(' '.join(lines).split())
    # drop the inline markers: **bold** and `code`
    clean = BOLD.sub(r'\1', clean)
    clean = INLINE_CODE.sub(r'\1', clean)
    parts = clean.split(' ')
    if len(parts) <= words:
        return clean
    return ' '.join(parts[:words]) + '…'
