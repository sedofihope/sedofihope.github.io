# sedofihope.github.io

Personal academic homepage of Sèdofi Hope Lanmayikpohoue, served at <https://sedofihope.github.io>.

Built with Jekyll and deployed natively by GitHub Pages from the `main` branch, without external plugin. A GitHub Actions workflow checks the build on pushes and pull requests targeting `main`; it does not deploy the site.

## Layout

| Path | Role |
|---|---|
| `_config.yml` | Site URL, identity, CV paths, news settings, navigation priorities, search console token |
| `_data/content_en.yml` | English content, reference version (served at `/`) |
| `_data/content_fr.yml` | French translation (served at `/fr/`) |
| `index.html`, `fr/index.html` | Home pages for the two languages |
| `news/index.html`, `fr/news/index.html` | News archives grouped by year |
| `_layouts/default.html` | Page shell: top bar, sidebar, footer |
| `_layouts/home.html` | Home page sections, rendered from either data file |
| `_layouts/news.html` | News archive layout |
| `_includes/head.html` | Title, description, hreflang, Open Graph, Twitter Card, JSON-LD |
| `_includes/vars.html` | Content selection, draft filtering and document availability |
| `_includes/icon.html` | Filled inline SVG icons |
| `_includes/links.html`, `file.html`, `authors.html`, `news-item.html`, `md.html`, `jsonld-orgs.html` | Shared rendering helpers |
| `_includes/analytics.html` | Umami analytics, loaded only when `JEKYLL_ENV=production` |
| `assets/css/main.css` | Styles, light and dark themes, print styles |
| `assets/js/site.js` | Theme toggle, priority+ navigation, active section, print |
| `assets/fonts/` | Source Serif 4 and Source Sans 3 woff2 subsets, `NOTICE.txt` and OFL licences |
| `assets/images/photo.jpeg` | Portrait, sidebar and `og:image` |
| `assets/cv/cv-en.pdf`, `assets/cv/cv-fr.pdf` | CV in each language, paths set in `_config.yml` |
| `assets/thesis/memoire-ingenieur.pdf` | Engineering thesis, linked from Education |
| `assets/communications/` | Slides and poster for scientific communications |
| `assets/publications/` | Paper PDFs and slides referenced by the `pdf` and `slides` fields of publications |
| `favicon.svg`, `favicon-32.png`, `apple-touch-icon.png` | SHL monogram icons |
| `sitemap.xml`, `robots.txt` | Search engine files; the sitemap lists both languages and their alternates |
| `google5cedff5a67abc636.html` | Google Search Console verification file |
| `scripts/check_site.py` | Local resource, internal link and sitemap checks |
| `.github/workflows/ci.yml` | Continuous integration workflow |

Links to documents (thesis, slides, posters, paper PDFs) stay hidden until the corresponding file exists in the repository. The CV link follows the page language and falls back to the other language when only one file exists.

## Editing content

1. Edit `_data/content_en.yml` first, then mirror the change in `_data/content_fr.yml`.
2. The English text is written in British English (spelling, date formats); keep it that way when editing.
3. `draft: true` keeps an entry in the data without displaying it.
4. A section with no displayed entry is hidden, together with its navigation link.
5. Empty optional fields (`count`, `pdf`, `doi`, `links`) are not displayed.
6. Google Scholar and DBLP links: uncomment the keys in `_config.yml`.
7. Links written in Markdown in the data files (`[text](https://...)`) open in a new tab automatically.
8. The Skills section is disabled with `skills: ""`. No Projects section is implemented yet.

## Top bar

Monogram on the left, sections centred, language and theme on the right.
The bar shows short labels (`nav` in the data files); section headings and
the "Menu" drop-down use the full titles (`sections`). At most `nav_max`
sections (6) are shown, chosen by `nav_priority` in `_config.yml`; fewer
when space is short, none below 40em, where everything is in "Menu".

## Typography

Source Serif 4 for headings and the name, Source Sans 3 for text and
navigation, both hosted in `assets/fonts/` (no external service). Details of
the subsets are in `assets/fonts/NOTICE.txt`. On French pages, a no-break space
is inserted automatically before `: ; ? !` and inside `« »`.

## Education, publications and communications

Education entries use `period`, `text`, optional `lines` and an optional `file`
for a local document. The doctorate entry carries the official thesis title and
supervisor.

Each publication has a `status`: `accepted` ("Accepted, to appear", or "Accepted
abstract" for a communication), `in_press` ("In press") or `published` (no
label). Titles and bibliographic references are not translated. The site owner
is marked `me: true` in `authors` and shown in bold; the corresponding author is
marked `corresponding: true` and gets an envelope before the name, explained by
a legend under the list.

A publication may carry `pdf` and `slides` (documents in
`/assets/publications/`) and a `doi`: they are shown only when set, and the
files only when they exist. The order on the page is PDF, Slides, DOI.

A communication may carry `links` to attach resources (slides, poster,
recording): a `label` plus either a `url` for a web page or a `file` for a
document in the repository, exactly as in news. File links stay hidden until
the file exists.

## Teaching, experience and service

All three are lists, shown in file order, most recent first. A teaching entry
has a `role`, a `place`, a `period`, `courses` and `other`. An experience entry
has a `period`, a `role` (shown in bold), an `org`, a `place` and a `text`. A
service entry uses the same fields, plus optional `links` to the organisation's
website. Only `period` is required; the other fields are shown when set. A
section with no visible entry is hidden, together with its navigation link.

## News

Each entry has a date, a bold `title`, a short `text` and optional `links`
(`url` for a web page, `file` for a document in the repository).

The home page shows the `news_limit` most recent entries (5, set in
`_config.yml`). With `news_archive: true`, older entries are reachable from
`/news/` and `/fr/news/`, grouped by year. With the archive disabled, older
entries sit in a native `<details>` element ("Show more" / "Show less").

## Search engines and metadata

- `robots.txt` allows everything and points to `sitemap.xml`, which lists both
  languages and the news archives with `hreflang` alternates.
- `_includes/head.html` sets titles, descriptions, canonical URLs, language
  alternates, Open Graph, Twitter Card and `ProfilePage` / `Person` JSON-LD.
- Structured data comes from the `jsonld` block of each content file
  (affiliation, alumni, memberships, address, research topics) and from
  `_config.yml` for identity and profile links.
- Google Search Console: the HTML verification file sits at the repository root.
  The meta tag token can also be set with `google_site_verification` in
  `_config.yml`.

## Local preview, build and checks

```sh
bundle config set --local path vendor/bundle
bundle install
bundle exec jekyll serve
```

Build and check the generated site before publishing:

```sh
JEKYLL_ENV=production bundle exec jekyll build
python3 scripts/check_site.py _site
```

`scripts/check_site.py` verifies local HTML references, CSS resources, URL
fragments and sitemap entries without network access. The CI workflow
(`.github/workflows/ci.yml`) validates YAML syntax, installs the bundle, builds
the site and runs the same checks. GitHub Pages remains responsible for
deployment from `main`.

## Credits

Icons: [Phosphor Icons](https://phosphoricons.com) (Fill weight, MIT licence)
and [Simple Icons](https://simpleicons.org) for brand logos (CC0).
