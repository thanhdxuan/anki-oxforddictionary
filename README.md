# Oxford Lookup for Anki

An Anki add-on and note type for learning English vocabulary with the
[Oxford Learner's Dictionary](https://www.oxfordlearnersdictionaries.com/).

Type a word, click **Add**, and the add-on fills in the word type, UK IPA,
UK pronunciation audio, definitions and example sentences, and makes a
fill-in-the-blank sentence from one of the examples. The note type then
generates up to four cards per word to practice it in different ways.

![screenshot](./images/screenshot.jpeg)

## Installation

1. Download the latest `oxford-lookup-<version>.ankiaddon` from the
   [Releases](https://github.com/thanhdxuan/anki-oxforddictionary/releases) page.
2. Double-click it, or in Anki go to **Tools → Add-ons → Install from file…**.
3. Restart Anki.

The add-on bundles its lookup program for Windows, macOS (Intel and Apple
Silicon) and Linux. Nothing else needs to be installed.

## Setting up the note type

The add-on fills fields by name, so you need a note type with these fields
(names are configurable, see [Configuration](#configuration)):

| Field | Filled by | Content |
|---|---|---|
| `Word` | you | The word to learn. This is what gets looked up. |
| `WordType` | add-on | e.g. `noun`, `exclamation, noun` |
| `IPA` | add-on | UK pronunciation, e.g. `/ˈrɪðəm/` |
| `Audio` | add-on | URL of the UK pronunciation audio (played from Oxford, not downloaded) |
| `Image` | you | The address (URL) of an image for the word |
| `NativeDefinition` | you | The meaning in your own language |
| `Definition` | add-on | All Oxford definitions, one per line |
| `Examples` | add-on | Up to 2 example sentences per definition |
| `ExampleBlank` | add-on | One example with the word replaced by `[____]` |

To create it:

1. **Tools → Manage Note Types → Add → Add: Basic**, and name it, e.g. `Oxford`.
2. **Fields…**: rename and add fields until you have the ones in the table above.
3. **Cards…**: create four card types in this order, and for each one paste
   `front.html` and `back.html` from the matching folder in [`templates/`](./templates):

   | # | Card type | Folder | You see | You answer |
   |---|---|---|---|---|
   | 1 | Recognition | `templates/recognition` | the word | its meaning |
   | 2 | Production | `templates/production` | the definition | type the word |
   | 3 | Listening | `templates/listening` | the audio | type the word |
   | 4 | Context | `templates/context` | the blank sentence | type the missing word |

4. Paste [`templates/styles.css`](./templates/styles.css) into the **Styling**
   section. It is shared by all four card types.

Anki only creates a card when its front has content, so a word without audio
gets no Listening card, and a word with no usable example gets no Context card.

Tip: enable **Bury related new cards** and **Bury related review cards** in the
deck options, so you don't see two cards of the same word on the same day.

### Hiding sections

At the top of `styles.css` there is a **CUSTOMIZE** block. To hide a section on
every card (e.g. the image or the native definition), remove the `/*` and `*/`
around its line.

## Usage

1. Open **Add**, choose the note type, and type a word in `Word` (e.g. `rhythm`).
2. Optionally fill `Image` and `NativeDefinition`.
3. Click **Add**. The lookup happens while the note is saved; the fields are
   filled in the saved note. Open it in the **Browse** window to see them.

How fields are filled:

- **Empty fields are always filled.** Fields you already filled are replaced
  only when `overwrite_existing` is `true` (the default).
- **A lookup never erases content.** If Oxford has nothing for a field (e.g. no
  examples), what you typed stays.
- **ExampleBlank uses the sentences in `Examples`.** If you typed your own
  examples and they were kept, the blank sentence is made from yours. Only
  sentences that contain the word are used, and one is picked at random.
- **Image is cleaned up.** Formatting the editor adds (`<div>`, `<br>`, spaces)
  is removed so only the address remains.
- Notes of other note types (without a `Word` field) are ignored.
- The add-on runs when a note is **added**, not when you edit an existing one.

If a word isn't found, the note is still added with the fields you typed.

## Configuration

**Tools → Add-ons → Oxford Audio Lookup → Config**:

| Key | Default | Meaning |
|---|---|---|
| `word_field` | `"Word"` | Field to look up |
| `wordtype_field` | `"WordType"` | Field for the word type |
| `ipa_field` | `"IPA"` | Field for the UK IPA |
| `audio_field` | `"Audio"` | Field for the audio URL |
| `image_field` | `"Image"` | Field whose address is cleaned up |
| `def_field` | `"Definition"` | Field for definitions |
| `examples_field` | `"Examples"` | Field for examples |
| `exampleblank_field` | `"ExampleBlank"` | Field for the blank sentence |
| `max_examples_per_definition` | `2` | Examples kept per definition (`0` for none) |
| `strip_html` | `false` | `true` separates lines with ` \| ` instead of line breaks |
| `timeout_seconds` | `5` | How long to wait for Oxford |
| `overwrite_existing` | `true` | Replace fields that already have content |

Set a field name to `""` to stop the add-on from filling that field.

## Development

The project has two parts:

- `oxford-lookup/`: a Go program that fetches an Oxford page and prints the
  word's data as JSON.
- `addon/`: the Python add-on that runs it and fills the note.

```
./addon/bin/oxford-lookup-darwin-arm64 -word hello
{"word":"hello","word_type":"exclamation, noun","ipa_uk":"/həˈləʊ/","audio_uk":"https://…","senses":[…]}
```

Exit codes: `0` success, `1` word not found (`not_found`, `no_entry`),
`2` network or other error.

Requirements: Go, Python 3.13 and [Poetry](https://python-poetry.org/)
(`poetry install --only=test --no-root`, as in CI).

| Command | What it does |
|---|---|
| `make build` | Build the Go program for all platforms into `addon/bin/` |
| `make test` | Run the Python and Go tests |
| `make preview` | Render every card type for the notes in `template-dev/samples.json`, then open `template-dev/out/index.html` in a browser |
| `make package` | Build `dist/oxford-lookup-<version>.ankiaddon` |

Releases are built by GitHub Actions when a `v*.*.*` tag is pushed.

## License

[MIT](./LICENSE)
