# A year in review with synthetic data

[简体中文](README.md) · [Poster PNG](demo_year_20261212_en.png) · [Editable SVG](demo_year_20261212_en.svg) · [Monthly report](demo_year_20261212_en.md)

The fictional sample runs through December 12, 2026. It records **192 active days** and 546 new sessions. October leads with 26 days. December has no commit data, so the 352 local commits cover only 11 months. [Check the original counts](../../skills/readme-skill/scripts/year_demo.json).

## Try it without installing the plugin

Run from the repository root with Python 3.9 or later. The command writes Chinese and English Markdown and SVG files under `output/`. File names include the cutoff date. Use `--out output/second` for a fresh directory on repeat runs. The tool refuses to overwrite existing files.

```sh
python3 skills/readme-skill/scripts/year_report.py --demo
```

The demo reads only the bundled synthetic counts. It never queries GitHub, session history, personal settings or repositories. Both outputs identify the data as synthetic. Use `--lang en` for English only or `--no-poster` for Markdown only.

## Use your own data

### Option 1 · Monthly totals

Replace these format examples with your own counts and save them as `output/months.json`. The local cutoff date is inclusive. Use two-digit month keys and omit months with no records. Keep all three fields for each included month. Use `null` for missing values and `0` only for a measured zero.

Save the JSON as UTF-8, with a maximum file size of 64 KiB (65,536 bytes, inclusive). Each of the three count fields must be `null` or an integer from 0 to 999,999 inclusive. `active_days` must also be at most the number of calendar days in that month (through the cutoff day for the cutoff month).

```json
{
  "through": "2025-12-31",
  "months": {
    "01": {"active_days": 12, "sessions": 25, "commits": 17},
    "02": {"active_days": 9, "sessions": 19, "commits": null}
  }
}
```

```sh
python3 skills/readme-skill/scripts/year_report.py --input output/months.json --lang en
```

| Field | Definition |
|---|---|
| `active_days` | Unique local session start dates. Two tools on the same day count once. At least one month must have this measure |
| `sessions` | New sessions. A thread continued on another day still counts once |
| `commits` | Independent local Git totals, deduplicated across checkouts |

When both `active_days` and `sessions` are known for a month, `sessions` must be at least `active_days` and zero must agree (both `0` or both positive); otherwise the renderer rejects the file with `active_days and sessions disagree`. Use `null` for an unknown measurement rather than inventing `0`.

- Invalid: `{"active_days": 2, "sessions": 1, "commits": null}` (fewer sessions than active days)
- Valid: `{"active_days": 1, "sessions": 2, "commits": null}` (corrected counts), `{"active_days": 0, "sessions": 0, "commits": null}` (measured zero), or `{"active_days": 2, "sessions": null, "commits": null}` (unknown sessions)

Monthly totals for separate tools cannot tell you how many days overlapped. Deduplicate dates first or report one tool at a time. Keep prompts, titles, accounts and project paths out of the JSON. The renderer rejects extra fields, duplicate keys, negative counts, impossible day counts and future cutoffs.

### Option 2 · Codex thread creation times only

Close the application using the database first. In a separate terminal, supply a cleanly closed SQLite database. The example expects integer Unix seconds in `threads.created_at`, as described in this repository. Other database layouts may differ.

```sh
python3 skills/readme-skill/scripts/year_report.py --codex-db "$HOME/.codex/state_5.sqlite" --lang en
```

The default range starts January 1 and ends today in local time. Use `--year 2025` for a past calendar year. The tool opens only the specified database in read-only mode and aggregates the creation timestamp column in SQL. It never queries titles, messages, project paths or Git history. Stored threads may include automation. They cannot measure human working hours. Months without records and local commits are unknown.

The renderer stops on a nonempty WAL or rollback journal. Use a cleanly closed database or monthly counts. Leave journal files intact. Results reflect retained records only. Keep databases and real inputs out of version control.

## Share and verify

- Check the dates, coverage and monthly breakdown before sharing. The standalone renderer runs offline. If you use an AI assistant, its own data settings apply.
- The included PNG previews show synthetic data only. On macOS, convert a generated SVG with `sips -s format png output/demo_year_20261212_en.svg --out output/preview.png`, substituting the file you just created.
- Run `python3 -m unittest discover -s tests -v` to check the examples, missing data, date boundaries and temporary database reads. The tests use no personal data.
