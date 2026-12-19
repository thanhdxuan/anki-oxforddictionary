"""
Preview the Anki card templates in a browser, without copying them into Anki.

For every note in samples.json and every card type in templates/<card>/,
writes out/<word>/<card>-front.html and -back.html, plus out/index.html
linking them all. Run with `make preview`.

This approximates Anki's template engine for the features our templates use:
  {{Field}}  {{#Field}}..{{/Field}}  {{^Field}}..{{/Field}}  {{FrontSide}}
  {{type:Field}}  {{hint:Field}}
It also applies Anki's card generation rule: no card is created when the
front renders no non-empty field. Script behavior and mobile clients still
need a final check in real Anki.

TODO: raise an error when a template references a field that is not in the
note (Anki rejects such templates; this renderer leaves the tag as-is).
"""

import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(HERE, "..", "templates")
STYLES_PATH = os.path.join(TEMPLATES_DIR, "styles.css")
SAMPLES_PATH = os.path.join(HERE, "samples.json")
OUT_DIR = os.path.join(HERE, "out")

# Must match the card order in your Anki note type: Anki adds the class
# card1, card2, ... to <body> in this order.
CARD_ORDER = ["recognition", "production", "listening", "context"]

COND_RE = re.compile(r"\{\{([#^])(\w+)\}\}(.*?)\{\{/\2\}\}", re.DOTALL)
# {{Field}} or {{filter:Field}}; FrontSide is handled separately.
TAG_RE = re.compile(r"\{\{(?:(\w+):)?(\w+)\}\}")


def is_empty(value: str | None) -> bool:
    """Anki treats a missing or whitespace-only field as empty."""
    return value is None or value.strip() == ""


def render_conditionals(template: str, fields: dict) -> str:
    """Resolve {{#F}}..{{/F}} (keep if F non-empty) and {{^F}}..{{/F}} (keep if empty).
    Recurses into kept sections so nested conditionals work."""

    def replace(m: re.Match) -> str:
        kind, name, inner = m.group(1), m.group(2), m.group(3)
        keep = not is_empty(fields.get(name))
        if kind == "^":
            keep = not keep
        return render_conditionals(inner, fields) if keep else ""

    return COND_RE.sub(replace, template)


def front_generates_card(front_template: str, fields: dict) -> bool:
    """Anki creates a card only if the front, after conditionals, references
    at least one non-empty field. Static text/HTML does not count."""
    resolved = render_conditionals(front_template, fields)
    return any(
        not is_empty(fields.get(name))
        for _filter, name in TAG_RE.findall(resolved)
        if name != "FrontSide"
    )


def render_type(field_value: str, side: str) -> str:
    """{{type:Field}}: an input on the front; on the back Anki shows a
    letter-by-letter comparison. We can't know what was typed, so the back
    shows the expected answer in Anki's markup (style it via #typeans)."""
    if side == "front":
        return '<input type="text" id="typeans" placeholder="type the answer">'
    return (
        '<div id="typeans"><code>'
        f'<span class="typeGood">{html.escape(field_value)}</span>'
        "</code></div>"
    )


def render_hint(name: str, field_value: str) -> str:
    """{{hint:Field}}: a link that reveals the field when clicked."""
    if is_empty(field_value):
        return ""
    return (
        f'<a class="hint" href="#" onclick="this.style.display=\'none\';'
        f"this.nextElementSibling.style.display='block';return false;\">"
        f"Show {html.escape(name)}</a>"
        f'<div class="hint" style="display: none">{field_value}</div>'
    )


def render_side(template: str, fields: dict, side: str) -> str:
    """Render one side of a card (FrontSide must already be substituted)."""
    template = render_conditionals(template, fields)

    def replace(m: re.Match) -> str:
        filt, name = m.group(1), m.group(2)
        if name not in fields:  # see TODO in module docstring
            return m.group(0)
        value = fields[name]
        if filt == "type":
            return render_type(value, side)
        if filt == "hint":
            return render_hint(name, value)
        if filt is None:
            return value
        return m.group(0)  # unknown filter: leave visible so it gets noticed

    return TAG_RE.sub(replace, template)


def render_card(front_tpl: str, back_tpl: str, fields: dict) -> tuple[str, str]:
    front = render_side(front_tpl, fields, "front")
    # On the back, {{FrontSide}} is the front rendered as the back sees it
    # (e.g. {{type:Word}} becomes the comparison instead of an input).
    front_on_back = render_side(front_tpl, fields, "back")
    back = render_side(back_tpl.replace("{{FrontSide}}", front_on_back), fields, "back")
    return front, back


def page(body: str, css_href: str, card_index: int, title: str) -> str:
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"<title>{html.escape(title)}</title>\n"
        f'<link rel="stylesheet" href="{css_href}">\n</head>\n'
        f'<body class="card card{card_index}">\n{body}\n</body>\n</html>\n'
    )


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "note"


def load_card_types() -> list[tuple[str, str, str]]:
    """Return (name, front, back) for each card type, in CARD_ORDER."""
    found = {
        d for d in os.listdir(TEMPLATES_DIR)
        if os.path.isfile(os.path.join(TEMPLATES_DIR, d, "front.html"))
    }
    unknown = found - set(CARD_ORDER)
    if unknown:
        raise SystemExit(f"card types missing from CARD_ORDER: {sorted(unknown)}")
    cards = []
    for name in CARD_ORDER:
        if name not in found:
            continue
        with open(os.path.join(TEMPLATES_DIR, name, "front.html"), encoding="utf-8") as f:
            front = f.read()
        with open(os.path.join(TEMPLATES_DIR, name, "back.html"), encoding="utf-8") as f:
            back = f.read()
        cards.append((name, front, back))
    return cards


def main() -> None:
    with open(SAMPLES_PATH, encoding="utf-8") as f:
        samples = json.load(f)
    cards = load_card_types()

    index_rows = []
    for note in samples:
        word = note.get("Word", "")
        note_dir = os.path.join(OUT_DIR, slug(word))
        os.makedirs(note_dir, exist_ok=True)
        css_href = os.path.relpath(STYLES_PATH, note_dir)

        links = []
        for i, (name, front_tpl, back_tpl) in enumerate(cards, start=1):
            if not front_generates_card(front_tpl, note):
                print(f"{word:>15} | {name:<12} | no card generated (front is empty)")
                links.append(f"<td><s>{name}</s> <small>(no card)</small></td>")
                continue
            front, back = render_card(front_tpl, back_tpl, note)
            for side, body in (("front", front), ("back", back)):
                path = os.path.join(note_dir, f"{name}-{side}.html")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(page(body, css_href, i, f"{word} · {name} · {side}"))
            print(f"{word:>15} | {name:<12} | ok")
            rel = slug(word)
            links.append(
                f'<td>{name}: <a href="{rel}/{name}-front.html">front</a> · '
                f'<a href="{rel}/{name}-back.html">back</a></td>'
            )
        index_rows.append(f"<tr><th>{html.escape(word)}</th>{''.join(links)}</tr>")

    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(
            "<!doctype html><meta charset=\"utf-8\"><title>Card preview</title>"
            "<table cellpadding=\"6\">" + "".join(index_rows) + "</table>"
        )
    print(f"\nopen {os.path.relpath(os.path.join(OUT_DIR, 'index.html'))}")


if __name__ == "__main__":
    main()
