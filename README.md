# Ronintelligence

Plain-language field briefs on land, water, air and the wider world. A static site built from Markdown.

## Add a brief

1. Add a file to `reports/`, named for its web address, for example `reports/great-salt-lake-2027.md`.
2. Start it with this header, then write the brief in Markdown. Open with a `## Bottom line` section.

   ```
   ---
   title: Great Salt Lake: where it stands in 2027
   date: 2027-01-15
   topic: Water
   summary: One or two sentences shown on the home page and in search results.
   ---
   ```

3. Commit to `main`. GitHub builds and publishes the site.

`topic` is one of Land, Water, Air, World or Organizations (the legend in `build.py`). Add `featured: yes` to put a brief at the top of the home page among briefs with the same date. Add `updated: YYYY-MM-DD` when you correct one.

## Briefs with numbered sources

Cite a source with `[^1]` in the text, and describe it at the end of the file:

```
[^1]: "the exact words quoted" [Name of the source](https://example.com/), who published it. Saved 2027-01-15.
```

These become a Sources section with links both ways. Two more header lines are optional: `drafted_with:` names the tool that wrote the draft (Claude if left out), and `sources_checked:` gives the number of sources. Put `{: .call }` on the line under a likelihood, such as `*Likely, moderate confidence.*`, to set it apart.

This repository is public, so drafts and pull requests here can be read by anyone. Finish reviewing a brief before pushing it.

## Preview on your own computer

```
pip install markdown
python3 build.py
```

Then open `_site/index.html`.

## One-time setup on GitHub

In the repository, go to Settings, then Pages, and set Source to "GitHub Actions". If you later use a custom domain, set it on the same screen; the build picks up the new address by itself.
