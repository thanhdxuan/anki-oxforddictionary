import html
import random
import re

BLANK = "[____]"
LINE_BREAK = re.compile(r"<br\s*/?>|</div>|</p>|</li>|\n", re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")


def should_lookup(word: str, complete: bool, overwrite: bool) -> bool:
    if not word:
        return False
    if not complete:
        return True
    return overwrite


def plain(value: str) -> str:
    return html.unescape(TAG.sub("", value)).strip()


def field_lines(value: str, separator: str = "<br>") -> list[str]:
    text = LINE_BREAK.sub("\n", value.replace(separator, "\n"))
    return [line for line in (plain(p) for p in text.split("\n")) if line]


def word_pattern(word: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(word)}(?!\w)", re.IGNORECASE)


def mask_word(text: str, word: str, mask: str = BLANK) -> str:
    if not word:
        return text
    return word_pattern(word).sub(lambda _: mask, text)


def pick_example(examples: list[str], word: str, rng=random) -> str:
    pattern = word_pattern(word)
    candidates = [e for e in examples if pattern.search(e)]
    if not candidates:
        return ""
    return rng.choice(candidates)


def make_blank(examples: list[str], word: str, rng=random) -> str:
    return html.escape(mask_word(pick_example(examples, word, rng), word))


def join_lines(items: list[str], separator: str = "<br>") -> str:
    return separator.join(html.escape(i) for i in items if i)


def image_address(value: str) -> str:
    lines = field_lines(value)
    return lines[0] if lines else ""


def build_values(
    res: dict, word: str, separator: str = "<br>", max_examples: int = 2
) -> dict[str, str]:
    senses = res.get("senses") or []
    definitions = [s.get("definition", "") for s in senses]
    examples = [
        e for s in senses for e in (s.get("examples") or [])[: max(max_examples, 0)]
    ]

    return {
        "word_type": html.escape(res.get("word_type", "")),
        "ipa_uk": html.escape(res.get("ipa_uk", "")),
        "audio_uk": res.get("audio_uk", ""),
        "definition": join_lines(definitions, separator),
        "examples": join_lines(examples, separator),
    }


def plan_updates(
    existing: dict[str, str],
    values: dict[str, str],
    word: str,
    overwrite: bool,
    separator: str = "<br>",
    rng=random,
) -> dict[str, str]:
    updates = {}
    for role, old in existing.items():
        new = values.get(role, "")
        if new and (not plain(old) or overwrite):
            updates[role] = new

    if "example_blank" in existing:
        if "examples" in existing:
            source = updates.get("examples", existing["examples"])
        else:
            source = values.get("examples", "")
        blank = make_blank(field_lines(source, separator), word, rng)
        if blank and (not plain(existing["example_blank"]) or overwrite):
            updates["example_blank"] = blank

    return updates
