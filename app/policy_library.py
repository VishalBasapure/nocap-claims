"""Look up policy wording by IRDAI UIN, so users never have to upload a 40-page PDF."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "policies.json"
_live_cache: dict[str, dict] = {}


@lru_cache(maxsize=1)
def _load() -> list[dict]:
    return json.loads(DATA.read_text(encoding="utf-8")).get("products", [])


def _norm(s: str) -> str:
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def _cache_key(uin: str, insurer: str, product: str) -> str:
    return "|".join((_norm(uin), _norm(insurer)[:12], _norm(product)[:24]))


def cache_live_policy(uin: str, insurer: str, product: str, policy: dict) -> None:
    if policy:
        _live_cache[_cache_key(uin, insurer, product)] = policy
        if policy.get("uin"):
            _live_cache[_cache_key(policy["uin"], "", "")] = policy


def find_policy(uin: str = "", insurer: str = "", product: str = "") -> dict:
    products = _load()
    n_uin = _norm(uin)
    if n_uin:
        for p in products:
            if _norm(p["uin"]) == n_uin:
                return p
        cached = _live_cache.get(_cache_key(uin, "", ""))
        if cached:
            return cached

    n_prod = _norm(product)
    n_ins = _norm(insurer)
    # Require at least 4 alphanumeric chars for product-name matching to avoid bogus substring hits
    if len(n_prod) >= 4:
        for p in products:
            if p.get("match_by_uin_only"):      # old/superseded versions: only an exact UIN may select them
                continue
            p_prod = _norm(p["product"])
            p_ins = _norm(p["insurer"])
            if n_prod in p_prod or p_prod in n_prod:
                if not n_ins or (len(n_ins) >= 4 and n_ins[:6] in p_ins):
                    return p
        cached = _live_cache.get(_cache_key(uin, insurer, product))
        if cached:
            return cached
    return {}


def list_products() -> list[dict]:
    return [{"uin": p["uin"], "insurer": p["insurer"], "product": p["product"], "is_demo": p.get("is_demo", False)}
            for p in _load()]
