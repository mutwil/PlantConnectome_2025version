"""Limits for public search and text-processing requests."""

import math
import re

from flask import abort, request
from werkzeug.exceptions import RequestEntityTooLarge

MAX_SEARCH = 200
MAX_TEXT = 100_000
MAX_BODY = 1_000_000
MAX_RESULTS = 5_000
SUMMARY_MODELS = {"gpt-4o-mini": 16_384}
SEARCH_ROUTES = {
    "author_search.preview_author_search",
    "author_search_results.author",
    "title_searches.title_search",
    "similarity_search.similarity",
    "api.api_author",
    "api.title_search",
    "api_normal",
    "api_substring",
}
SEARCH_PREFIXES = {"normal", "exact", "substring", "alias", "non_alpha", "paired_entity"}


def bounded_text(value, field, maximum=MAX_SEARCH, *, allow_empty=False):
    if (not isinstance(value, str) or len(value) > maximum or "\x00" in value
            or (not allow_empty and not value.strip())):
        abort(400, description=f"{field} must be a string of at most {maximum} characters.")
    return value


def json_object(fields):
    check_body_size()
    try:
        data = request.get_json(silent=True)
    except RequestEntityTooLarge:
        abort(400, description="Request body is too large.")
    if not isinstance(data, dict) or data.keys() - fields:
        abort(400, description="Expected a JSON object with supported fields.")
    return data


def check_body_size():
    if request.content_length is not None and request.content_length > MAX_BODY:
        abort(400, description="Request body is too large.")
    # Flask 3.1 applies this while reading a body, including a streamed body.
    request.max_content_length = MAX_BODY


def numeric(value, field, minimum, maximum, *, whole=False):
    # The existing browser sliders submit numeric strings.
    if isinstance(value, str) and len(value) <= 16 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
        value = float(value)
    if (type(value) not in (int, float) or not minimum <= value <= maximum
            or not math.isfinite(value) or (whole and int(value) != value)):
        abort(400, description=f"{field} must be {'an integer' if whole else 'a number'} from {minimum} to {maximum}.")
    return int(value) if whole else value


def text_list(value, field, count, maximum=MAX_SEARCH):
    if not isinstance(value, list) or len(value) > count:
        abort(400, description=f"{field} must be a list of at most {count} strings.")
    return [bounded_text(item, field, maximum) for item in value]


def validate_search_request():
    endpoint = request.endpoint or ""
    if (endpoint not in SEARCH_ROUTES and endpoint.partition("_results")[0] not in SEARCH_PREFIXES
            and endpoint not in {"index", "form", "catalogue_search.catalogue",
                                 "similarity_search.similarity_form", "exact_multi", "alias_multi",
                                 "substring_multi"}):
        return
    if len(request.query_string) > 8192 or len(request.args) > 32:
        abort(400, description="Too many query parameters.")
    for name, values in request.args.lists():
        bounded_text(name, "Parameter name", 64)
        if len(values) != 1:
            abort(400, description="Duplicate query parameter.")
        bounded_text(values[0], name, allow_empty=True)
    for field, value in (request.view_args or {}).items():
        bounded_text(value, field, MAX_SEARCH + 6 if field == "multi_query" and value.endswith("_multi") else MAX_SEARCH)
    query = (request.view_args or {}).get("query")
    if query is not None and endpoint in {"title_searches.title_search", "api.title_search"}:
        pmids = query.replace(";", " ").split()
        if not pmids or any(not re.fullmatch(r"[0-9]{1,10}", pmid) or int(pmid) == 0 for pmid in pmids):
            abort(400, description="Expected a list of numeric PubMed IDs.")
    if request.method == "POST":
        check_body_size()
