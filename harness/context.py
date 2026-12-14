"""Preflight the public teaching environment without inspecting a user's systems."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_DATE = "2026-12-14"
APPROVED = {
    "health": "a786ffe3fb1af207b1a3f750d512c4e8cfbd2e953885691d3198e6a8fa2a5cd1",
    "law": "4f6419e718ce1cb08c851e5c11a9d39f56f97543ef109034c342b3c90133e3d0",
}
SOURCES = {
    "CSP": ("CSP · R. 1112-1-2", "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000055230260"),
    "RGPD": ("RGPD · art. 28", "https://eur-lex.europa.eu/legal-content/FR/TXT/?uri=CELEX%3A32016R0679#art_28"),
    "CNIL": ("CNIL · chapitre IV", "https://www.cnil.fr/fr/reglement-europeen-protection-donnees/chapitre4"),
    "HDS": ("CSP · L. 1111-8", "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000049577902"),
    "ANS": ("ANS · vérification des certificats HDS",
            "https://esante.gouv.fr/produits-services/cybersecurite/hds/liste-des-hebergeurs-certifies"),
}


def get_case(domain: str) -> dict:
    if domain not in APPROVED:
        raise ValueError("unapproved case")
    path = ROOT / "harness" / "cases" / f"{domain}.json"
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != APPROVED[domain]:
        raise ValueError("unapproved case content")
    return json.loads(raw.decode("utf-8"))


def manifest(domain: str) -> dict:
    payload = (ROOT / "harness" / "environment.json").read_text(encoding="utf-8")
    config = json.loads(payload)
    boundaries = {
        "classification": "synthetic-public", "inference": "loopback-only",
        "connectors": [], "write_back": False, "review_required": True,
        "max_calls_per_case": 2, "logging": "structured-only",
    }
    # Compare canonical JSON to keep booleans distinct from integers.
    if json.dumps(config["boundary"], sort_keys=True) != json.dumps(boundaries, sort_keys=True):
        raise ValueError("environment outside teaching boundary")
    return config["scenarios"][domain]


def infrastructure(domain: str) -> list[dict]:
    scenario = manifest(domain)
    expected = {"origin", "destination", "residency", "backups", "assurance"}
    if set(scenario) != expected or not all(isinstance(s, str) and s.strip() for s in scenario.values()):
        raise ValueError("incomplete environment")
    return [
        {"label": label, "value": value, "status": status}
        for label, value, status in (
            ("Source fictive", scenario["origin"], "declared"),
            ("Zone de revue", scenario["destination"], "declared"),
            ("Frontière technique", "Extraits publics → modèle local → identifiants de lignes. Aucun connecteur métier.", "declared"),
            ("Résidence", scenario["residency"], "verify"),
            ("Sauvegardes", scenario["backups"], "verify"),
            ("Pièces à obtenir", scenario["assurance"], "verify"),
        )
    ]


def sources(domain: str) -> list[dict]:
    keys = ("CSP",) if domain == "health" else ("RGPD", "CNIL", "HDS", "ANS")
    return [{"id": key, "title": SOURCES[key][0], "url": SOURCES[key][1]} for key in keys]
