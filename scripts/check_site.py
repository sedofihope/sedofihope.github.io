#!/usr/bin/env python3
"""Check local resources and internal links in the generated Jekyll site.

The script works on the contents of `_site` after a Jekyll build. It verifies
that local HTML references, CSS `url(...)` resources, fragment identifiers and
sitemap URLs all point to files that exist. External links are not fetched.
"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


REFERENCE_ATTRIBUTES: dict[str, tuple[str, ...]] = {
    "a": ("href",),
    "area": ("href",),
    "audio": ("src",),
    "embed": ("src",),
    "iframe": ("src",),
    "img": ("src",),
    "link": ("href",),
    "script": ("src",),
    "source": ("src",),
    "video": ("src",),
}

SRCSET_TAGS = {"img", "source"}
CSS_URL_RE = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)")
HTML_SUFFIXES = {".html", ".htm"}
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
XHTML_NS = "{http://www.w3.org/1999/xhtml}"


class PageParser(HTMLParser):
    """Collect element IDs and local reference attributes from an HTML page."""

    def __init__(self) -> None:
        """Initialise an empty parser."""
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.references: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Collect IDs and references from one start tag.

        Args:
            tag: Lower-case HTML tag name.
            attrs: Attribute names and values for the tag.
        """
        values = {name.lower(): value for name, value in attrs}
        element_id = values.get("id")
        if element_id:
            self.ids.add(element_id)
        name = values.get("name")
        if tag == "a" and name:
            self.ids.add(name)

        for attribute in REFERENCE_ATTRIBUTES.get(tag, ()):
            value = values.get(attribute)
            if value and value.strip():
                self.references.append((tag, value.strip()))

        if tag in SRCSET_TAGS:
            srcset = values.get("srcset")
            if srcset:
                for candidate in srcset.split(","):
                    url = candidate.strip().split(" ", 1)[0]
                    if url:
                        self.references.append((tag, url))


def parse_html(path: Path, cache: dict[Path, PageParser]) -> PageParser:
    """Parse an HTML file, reusing a cache of already parsed pages.

    Args:
        path: Path to the HTML file.
        cache: Mapping of resolved page paths to their parsed data.

    Returns:
        The parser containing IDs and references for the page.
    """
    resolved = path.resolve()
    if resolved not in cache:
        parser = PageParser()
        parser.feed(resolved.read_text(encoding="utf-8"))
        parser.close()
        cache[resolved] = parser
    return cache[resolved]


def is_ignored_reference(reference: str) -> bool:
    """Return whether a URL should be ignored by the local checks.

    Args:
        reference: Raw URL found in HTML or CSS.

    Returns:
        True for external URLs and non-navigational schemes.
    """
    value = reference.strip()
    if not value:
        return True
    if value.startswith("//"):
        return True
    parts = urlsplit(value)
    return bool(parts.scheme or parts.netloc)


def resolve_local_target(
    site_root: Path,
    source: Path,
    reference: str,
) -> tuple[Path, str] | None:
    """Resolve a local URL to a file inside the generated site.

    Args:
        site_root: Root directory of the built site.
        source: File containing the reference.
        reference: Raw local URL.

    Returns:
        The target path and URL fragment, or None when the URL is external.
    """
    if is_ignored_reference(reference):
        return None

    parts = urlsplit(reference.strip())
    fragment = unquote(parts.fragment)
    path_text = unquote(parts.path)

    if not path_text:
        candidate = source.resolve()
    elif path_text.startswith("/"):
        candidate = (site_root / path_text.lstrip("/")).resolve()
    else:
        candidate = (source.parent / path_text).resolve()

    if candidate.is_dir() or path_text.endswith("/"):
        candidate = candidate / "index.html"

    return candidate, fragment


def check_html_page(
    site_root: Path,
    source: Path,
    cache: dict[Path, PageParser],
    errors: list[str],
) -> int:
    """Check every local reference on one HTML page.

    Args:
        site_root: Root directory of the built site.
        source: HTML page to inspect.
        cache: Mapping of resolved HTML paths to parsed data.
        errors: List collecting error messages.

    Returns:
        Number of local references checked.
    """
    parser = parse_html(source, cache)
    checked = 0
    root = site_root.resolve()

    for _tag, reference in parser.references:
        resolved = resolve_local_target(root, source, reference)
        if resolved is None:
            continue
        checked += 1
        target, fragment = resolved
        relative_source = source.relative_to(root)

        if not target.is_relative_to(root):
            errors.append(f"{relative_source}: reference escapes site root: {reference}")
            continue
        if not target.is_file():
            errors.append(f"{relative_source}: missing target: {reference}")
            continue
        if fragment and target.suffix.lower() in HTML_SUFFIXES:
            target_parser = parse_html(target, cache)
            if fragment not in target_parser.ids:
                errors.append(
                    f"{relative_source}: missing fragment #{fragment}: {reference}"
                )
    return checked


def check_css_files(site_root: Path, errors: list[str]) -> int:
    """Check local `url(...)` resources referenced by generated stylesheets.

    Args:
        site_root: Root directory of the built site.
        errors: List collecting error messages.

    Returns:
        Number of CSS asset references checked.
    """
    checked = 0
    root = site_root.resolve()
    for stylesheet in sorted(root.rglob("*.css")):
        content = stylesheet.read_text(encoding="utf-8")
        for match in CSS_URL_RE.finditer(content):
            reference = match.group(2).strip()
            if is_ignored_reference(reference):
                continue
            checked += 1
            parts = urlsplit(reference)
            path_text = unquote(parts.path)
            if path_text.startswith("/"):
                target = (root / path_text.lstrip("/")).resolve()
            else:
                target = (stylesheet.parent / path_text).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                relative_css = stylesheet.relative_to(root)
                errors.append(f"{relative_css}: missing CSS resource: {reference}")
    return checked


def check_sitemap(site_root: Path, errors: list[str]) -> int:
    """Validate the sitemap and check that its URLs map to generated pages.

    Args:
        site_root: Root directory of the built site.
        errors: List collecting error messages.

    Returns:
        Number of sitemap URLs checked.
    """
    sitemap = site_root / "sitemap.xml"
    if not sitemap.is_file():
        return 0

    try:
        tree = ET.parse(sitemap)
    except ET.ParseError as error:
        errors.append(f"sitemap.xml: invalid XML: {error}")
        return 0

    root = site_root.resolve()
    checked = 0
    for url_element in tree.getroot().findall(f"{SITEMAP_NS}url"):
        loc = url_element.find(f"{SITEMAP_NS}loc")
        if loc is None or not (loc.text or "").strip():
            errors.append("sitemap.xml: url entry without loc")
            continue
        checked += 1
        references = [(loc.text or "").strip()]
        for alternate in url_element.findall(f"{XHTML_NS}link"):
            href = alternate.get("href")
            if href:
                references.append(href)

        for reference in references:
            parts = urlsplit(reference)
            path_text = unquote(parts.path)
            target = (root / path_text.lstrip("/")).resolve()
            if path_text.endswith("/") or target.is_dir():
                target = target / "index.html"
            if not target.is_relative_to(root) or not target.is_file():
                errors.append(f"sitemap.xml: missing URL target: {reference}")
    return checked


def check_site(site_dir: Path) -> tuple[int, int, int, list[str]]:
    """Run all checks on a built site directory.

    Args:
        site_dir: Path to the generated `_site` directory.

    Returns:
        A tuple with the number of HTML pages, HTML references, CSS references
        and the list of errors.
    """
    site_root = site_dir.resolve()
    if not site_root.is_dir():
        return 0, 0, 0, [f"site directory not found: {site_dir}"]

    errors: list[str] = []
    cache: dict[Path, PageParser] = {}
    pages = sorted(
        path for path in site_root.rglob("*") if path.suffix.lower() in HTML_SUFFIXES
    )
    html_references = 0
    for page in pages:
        html_references += check_html_page(site_root, page, cache, errors)

    css_references = check_css_files(site_root, errors)
    check_sitemap(site_root, errors)
    return len(pages), html_references, css_references, errors


def main(argv: list[str]) -> int:
    """Run the site checks and print a summary.

    Args:
        argv: Command-line arguments, with an optional site directory.

    Returns:
        Process exit code: 0 when no error is found, 1 otherwise.
    """
    site_dir = Path(argv[1]) if len(argv) > 1 else Path("_site")
    pages, html_references, css_references, errors = check_site(site_dir)

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"{len(errors)} error(s) found.")
        return 1

    print(
        f"OK: {pages} HTML pages, {html_references} local HTML references and "
        f"{css_references} CSS resources checked."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
