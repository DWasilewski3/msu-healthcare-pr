"""Source tiers and the backfill score. Routine specialty papers land under 25."""

from __future__ import annotations

import re
from urllib.parse import urlparse

TIER_POINTS = {1: 40, 2: 18, 3: 10}

# Flagship and true family titles. Nature Communications, Science Advances,
# and Cell Reports are included as family titles. Scientific Reports is not.
TIER1_EXACT = {
    "new england journal of medicine",
    "nejm",
    "jama",
    "bmj",
    "annals of internal medicine",
    "journal of clinical investigation",
    "nature",
    "nature medicine",
    "nature genetics",
    "nature biotechnology",
    "nature immunology",
    "nature neuroscience",
    "nature communications",
    "nature methods",
    "nature protocols",
    "nature microbiology",
    "nature biomedical engineering",
    "nature metabolism",
    "nature cancer",
    "nature aging",
    "nature cardiovascular research",
    "nature chemical biology",
    "nature cell biology",
    "nature structural & molecular biology",
    "nature structural and molecular biology",
    "nature materials",
    "nature nanotechnology",
    "nature human behaviour",
    "nature mental health",
    "nature food",
    "nature computational science",
    "nature machine intelligence",
    "science",
    "science advances",
    "science translational medicine",
    "science immunology",
    "science signaling",
    "science robotics",
    "cell",
    "cancer cell",
    "molecular cell",
    "cell metabolism",
    "cell stem cell",
    "developmental cell",
    "immunity",
    "neuron",
    "current biology",
    "cell reports",
    "cell reports medicine",
    "cell chemical biology",
    "cell host & microbe",
    "cell host and microbe",
    "cell systems",
}

TIER1_PREFIXES = ("nature reviews ", "jama ", "lancet", "cell reports")

MEGA_EXACT = {
    "scientific reports",
    "plos one",
    "cureus",
    "heliyon",
    "peerj",
    "international journal of environmental research and public health",
    "international journal of molecular sciences",
    "molecules",
    "nutrients",
    "cancers",
    "cells",
    "sensors",
    "antioxidants",
    "biomedicines",
    "journal of clinical medicine",
    "diagnostics",
    "healthcare",
    "ijerph",
    "life",
    "medicina",
    "biology",
    "vaccines",
    "viruses",
    "microorganisms",
    "pharmaceutics",
    "polymers",
    "applied sciences",
    "sustainability",
}

MEGA_PREFIXES = ("frontiers in ", "frontiers of ")

OWNED_HOSTS = {
    "msu.edu",
    "msutoday.msu.edu",
    "eurekalert.org",
    "newswise.com",
    "henryfordmsu.org",
    "pubmed.ncbi.nlm.nih.gov",
    "www.ncbi.nlm.nih.gov",
    "europepmc.org",
    "api.openalex.org",
    "openalex.org",
    "doi.org",
    "dx.doi.org",
    "reporter.nih.gov",
    "api.reporter.nih.gov",
}

TIER1_NEWS_HOSTS = {
    "nytimes.com",
    "wsj.com",
    "washingtonpost.com",
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "bbc.co.uk",
    "cnn.com",
    "npr.org",
    "statnews.com",
    "kffhealthnews.org",
    "kff.org",
}

TIER2_NEWS_HOSTS = {
    "freep.com",
    "bridgemi.com",
    "lansingstatejournal.com",
    "mlive.com",
    "detroitnews.com",
    "crainsdetroit.com",
    "michiganpublic.org",
    "wkar.org",
    "modernhealthcare.com",
    "healthleadersmedia.com",
    "fiercehealthcare.com",
    "medpagetoday.com",
}


def normalize_journal(name: str) -> str:
    text = (name or "").lower().replace("&", " and ")
    text = text.replace("–", " ").replace("—", " ").replace("-", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if text.startswith("the "):
        text = text[4:]
    return text


def journal_tier(name: str, citedness: float | None = None) -> int:
    key = normalize_journal(name)
    if not key:
        return 3
    if key in MEGA_EXACT or any(key.startswith(prefix) for prefix in MEGA_PREFIXES):
        return 3
    if key in TIER1_EXACT or any(key.startswith(prefix) for prefix in TIER1_PREFIXES):
        # "lancet" prefix must be the Lancet family, not a one-off title.
        if key.startswith("lancet") and not (key == "lancet" or key.startswith("lancet ")):
            pass
        else:
            return 1
    if key.startswith("nature ") and "conservation" not in key and "environment and pollution" not in key:
        return 1
    if citedness is not None and citedness >= 25:
        return 1
    if citedness is not None and citedness >= 4:
        return 2
    if citedness is None:
        return 2
    return 3


def host_of(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def news_tier(url: str) -> int:
    host = host_of(url)
    if host in TIER1_NEWS_HOSTS or any(host.endswith("." + item) for item in TIER1_NEWS_HOSTS):
        return 1
    if host in TIER2_NEWS_HOSTS or any(host.endswith("." + item) for item in TIER2_NEWS_HOSTS):
        return 2
    return 3


def is_owned(url: str) -> bool:
    host = host_of(url)
    if host in OWNED_HOSTS:
        return True
    return host.endswith(".msu.edu") or host == "msu.edu"


def outlet_points(sources: list[dict]) -> int:
    """Points for independent outlets beyond the primary source."""
    if not sources:
        return 0
    primary = host_of(sources[0]["url"])
    extras = set()
    for source in sources[1:]:
        host = host_of(source["url"])
        if host == primary or is_owned(source["url"]):
            continue
        extras.add(host)
    if not extras:
        return 0
    if len(extras) == 1:
        return 8
    return 15


def is_major_trial(title: str) -> bool:
    text = title.lower()
    if "randomized" in text and "trial" in text:
        return True
    if "randomised" in text and "trial" in text:
        return True
    if "phase 3" in text or "phase iii" in text or "phase 3 trial" in text:
        return True
    if "clinical practice guideline" in text or "practice guideline" in text:
        return True
    return False


def is_leadership(title: str) -> bool:
    text = title.lower()
    phrases = (
        "named dean",
        "appointed dean",
        "new dean",
        "dean of the college",
        "named chair",
        "appointed chair",
        "department chair",
        "named director",
        "appointed director",
        "interim dean",
    )
    return any(phrase in text for phrase in phrases)


def is_major_honor(title: str) -> bool:
    text = title.lower()
    phrases = (
        "national academy of medicine",
        "national academy of sciences",
        "named a fellow",
        "elected a fellow",
        "elected fellow",
        "lifetime achievement",
        "distinguished professor",
        "nobel",
    )
    return any(phrase in text for phrase in phrases)


def score_parts(best_tier: int, type_points: int, sources: list[dict], significance: int) -> tuple[int, str]:
    tier_points = TIER_POINTS[best_tier]
    extra = outlet_points(sources)
    significance = max(0, min(15, significance))
    type_points = max(0, min(25, type_points))
    total = min(100, tier_points + type_points + extra + significance + 5)
    reason = (
        f"Source tier {best_tier} {tier_points}; type {type_points}; "
        f"extra outlets {extra}; significance {significance}; recency 5."
    )
    return total, reason


def publication_points(journal: str, title: str, citedness: float | None) -> tuple[int, int, int]:
    """Return best tier, type points, significance for a paper."""
    tier = journal_tier(journal, citedness)
    type_points = 25 if tier == 1 else 0
    significance = 8 if tier <= 2 and is_major_trial(title) else 0
    return tier, type_points, significance
