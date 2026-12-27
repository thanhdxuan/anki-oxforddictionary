from anki import collection, decks, hooks, notes, utils
from aqt import mw

from .backend import GoBackend
from .models import OxfordLookupError, OxfordLookupFailed
from .rules import build_values, image_address, plain, plan_updates, should_lookup

config = mw.addonManager.getConfig(__name__)
logger = mw.addonManager.get_logger(__name__)
ADDON_NAME = "oxford-lookup"

be = GoBackend()


def oxfordlookup_audiouk(
    col: collection.Collection, note: notes.Note, deck_id: decks.DeckId
) -> None:
    if config is None:
        logger.error("no config file found for the addon %s", ADDON_NAME)
        return

    try:
        wf = config["word_field"]
        af = config["audio_field"]
        to = config["timeout_seconds"]
        ow_if_existing = config["overwrite_existing"]
    except KeyError as e:
        logger.error("missing key in the addon config: %s", e)
        return

    if wf not in note:
        return

    imgf = config.get("image_field", "")
    if imgf and imgf in note:
        note[imgf] = image_address(note[imgf])

    target_fields = {
        "word_type": config.get("wordtype_field", ""),
        "ipa_uk": config.get("ipa_field", ""),
        "definition": config.get("def_field", ""),
        "examples": config.get("examples_field", ""),
        "example_blank": config.get("exampleblank_field", ""),
        "audio_uk": af,
    }
    fields = {r: name for r, name in target_fields.items() if name and name in note}
    existing = {r: note[name] for r, name in fields.items()}

    word = utils.strip_html(note[wf]).strip()
    complete = all(plain(v) for v in existing.values())
    if not should_lookup(word, complete=complete, overwrite=ow_if_existing):
        return

    separator = " | " if config.get("strip_html", False) else "<br>"

    try:
        res = be.run_cmd(word=word, timeout=to)
        values = build_values(
            res,
            word,
            separator=separator,
            max_examples=config.get("max_examples_per_definition", 2),
        )
        updates = plan_updates(
            existing, values, word, overwrite=ow_if_existing, separator=separator
        )
        for r, value in updates.items():
            note[fields[r]] = value

    except FileNotFoundError as e:
        logger.error("not found oxford backend binary %s", e)
    except OxfordLookupFailed:
        logger.exception("error when looking up word=%r", word)
    except OxfordLookupError:
        logger.warning("word not found on Oxford: %r", word)
    except Exception:
        logger.exception("bug while looking up %r", word)


hooks.note_will_be_added.append(oxfordlookup_audiouk)
