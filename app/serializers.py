"""Convert internal records into schema.org markup."""

from __future__ import annotations

from typing import Any


def dataset_jsonld(d: dict, base_url: str) -> dict:
    """schema.org/Dataset markup so search engines (e.g. Google Dataset Search) can index entries."""
    base = base_url.rstrip("/")
    org = d["organization"]
    ld: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": d["title"],
        "description": d["description"] or d["title"],
        "url": f"{base}/datasets/{d['slug']}",
        "sameAs": d["source_url"],
        "keywords": d["tags"] + [c["name"] for c in d["categories"]],
        "isAccessibleForFree": True,
        "creator": {"@type": "Organization", "name": org["name"], **({"url": org["website"]} if org["website"] else {})},
        "publisher": {"@type": "Organization", "name": org["name"]},
        "spatialCoverage": {"@type": "Place", "name": d["geographic_coverage"] or "Bangladesh"},
        "inLanguage": d["languages"],
    }
    if d["temporal_start"] or d["temporal_end"]:
        ld["temporalCoverage"] = f"{d['temporal_start'] or '..'}/{d['temporal_end'] or '..'}"
    if d["license"]:
        ld["license"] = d["license"]
    if d["download_url"]:
        ld["distribution"] = [{"@type": "DataDownload", "contentUrl": d["download_url"],
                               "encodingFormat": d["formats"][0] if d["formats"] else None}]
    return ld


# --------------------------------------------------------------------------- public metadata exports

# Fields in the CSV/JSON exports, in order. Internal bookkeeping (row ids, view counts,
# page fingerprints, who verified a record) stays out.
EXPORT_FIELDS = [
    "slug", "title", "publisher", "publisher_acronym", "publisher_type", "description",
    "categories", "subcategories", "tags", "formats", "source_url", "download_url",
    "geographic_coverage", "geographic_level", "temporal_start", "temporal_end",
    "update_frequency", "license", "languages", "verification_status", "verified_at",
    "evidence_url", "evidence_note", "link_status", "http_status", "link_checked_at",
    "source_changed_at", "updated_at", "page_url",
]

_LIST_FIELDS = {"categories", "subcategories", "tags", "formats", "languages"}


def dataset_public(d: dict, base_url: str) -> dict:
    """A dataset record as published in the CSV/JSON exports."""
    org = d["organization"]
    out = {k: d.get(k) for k in EXPORT_FIELDS}
    out |= {
        "publisher": org["name"],
        "publisher_acronym": org["acronym"],
        "publisher_type": org["org_type"],
        "categories": [c["name"] for c in d["categories"]],
        "subcategories": [c["name"] for c in d["subcategories"]],
        "page_url": f"{base_url.rstrip('/')}/datasets/{d['slug']}",
    }
    return out


def csv_cell(value) -> str | int | None:
    """One CSV cell: lists joined with "; ", and text that a spreadsheet would run as a formula made inert."""
    if isinstance(value, list):
        value = "; ".join(str(v) for v in value)
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value
