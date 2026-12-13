from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# 18 high-frequency chronic & acute care concepts aligned to SNOMED CT, WHO ICD-11,
# CDC Everyday Words, and Singapore/ASEAN multilingual care (en, zh-Hans, ms, ta, es, ar).
CORE_ONTOLOGY_REGISTRY: dict[str, dict[str, Any]] = {
    "hypertension": {
        "sctid": "38341003",
        "icd11": "BA00",
        "plain_en": "high blood pressure",
        "translations": {
            "en": "high blood pressure",
            "zh-Hans": "高血压",
            "ms": "tekanan darah tinggi",
            "ta": "உயர் இரத்த அழுத்தம்",
            "es": "presión arterial alta",
            "ar": "ارتفاع ضغط الدم",
        },
    },
    "myocardial infarction": {
        "sctid": "22298006",
        "icd11": "BA41",
        "plain_en": "heart attack",
        "translations": {
            "en": "heart attack",
            "zh-Hans": "心脏病发作（心肌梗死）",
            "ms": "serangan jantung",
            "ta": "மாரடைப்பு",
            "es": "ataque al corazón",
            "ar": "نوبة قلبية",
        },
    },
    "cerebrovascular accident": {
        "sctid": "230690007",
        "icd11": "8B20",
        "plain_en": "stroke",
        "translations": {
            "en": "stroke",
            "zh-Hans": "中风（脑卒中）",
            "ms": "strok (angin ahmar)",
            "ta": "பக்கவாதம்",
            "es": "derrame cerebral",
            "ar": "سكتة دماغية",
        },
    },
    "chronic kidney disease": {
        "sctid": "709044004",
        "icd11": "GB61",
        "plain_en": "long-term kidney disease",
        "translations": {
            "en": "long-term kidney disease",
            "zh-Hans": "慢性肾脏病",
            "ms": "penyakit buah pinggang kronik",
            "ta": "நாள்பட்ட சிறுநீரக நோய்",
            "es": "enfermedad renal crónica",
            "ar": "مرض الكلى المزمن",
        },
    },
    "type 2 diabetes mellitus": {
        "sctid": "44054006",
        "icd11": "5A11",
        "plain_en": "type 2 diabetes (high blood sugar)",
        "translations": {
            "en": "type 2 diabetes (high blood sugar)",
            "zh-Hans": "2型糖尿病",
            "ms": "kencing manis jenis 2",
            "ta": "வகை 2 நீரிழிவு நோய்",
            "es": "diabetes tipo 2",
            "ar": "داء السكري من النوع الثاني",
        },
    },
    "heart failure": {
        "sctid": "84114007",
        "icd11": "BD10",
        "plain_en": "weakened heart pumping (heart failure)",
        "translations": {
            "en": "weakened heart pumping (heart failure)",
            "zh-Hans": "心力衰竭",
            "ms": "kegagalan jantung",
            "ta": "இதய செயலிழப்பு",
            "es": "insuficiencia cardíaca",
            "ar": "قصور القلب",
        },
    },
    "hypoglycemia": {
        "sctid": "302866003",
        "icd11": "5A21",
        "plain_en": "dangerously low blood sugar",
        "translations": {
            "en": "dangerously low blood sugar",
            "zh-Hans": "低血糖",
            "ms": "gula darah terlalu rendah",
            "ta": "குறைந்த இரத்த சர்க்கரை",
            "es": "nivel bajo de azúcar en la sangre",
            "ar": "انخفاض سكر الدم",
        },
    },
    "placebo": {
        "sctid": "182886004",
        "icd11": "N/A",
        "plain_en": "dummy pill with no active medicine",
        "translations": {
            "en": "dummy pill with no active medicine",
            "zh-Hans": "安慰剂（不含有效药物的对照药片）",
            "ms": "pil plasebo (tiada ubat aktif)",
            "ta": "மருந்தற்ற போலி மாத்திரை",
            "es": "pastilla sin medicamento activo (placebo)",
            "ar": "دواء وهمي بدون مادة فعالة",
        },
    },
    "atrial fibrillation": {
        "sctid": "49436004",
        "icd11": "BC81.3",
        "plain_en": "irregular, often fast heartbeat",
        "translations": {
            "en": "irregular, often fast heartbeat",
            "zh-Hans": "心房颤动（心律不齐）",
            "ms": "degupan jantung tidak sekata (fibrilasi atrium)",
            "ta": "சீரற்ற இதயத் துடிப்பு",
            "es": "latido cardíaco irregular (fibrilación auricular)",
            "ar": "الرجفان الأذيني (عدم انتظام ضربات القلب)",
        },
    },
    "hypercholesterolemia": {
        "sctid": "13644009",
        "icd11": "5C80.0",
        "plain_en": "high cholesterol in the blood",
        "translations": {
            "en": "high cholesterol in the blood",
            "zh-Hans": "高胆固醇血症",
            "ms": "kolesterol darah tinggi",
            "ta": "அதிக இரத்த கொழுப்பு",
            "es": "colesterol alto en la sangre",
            "ar": "ارتفاع الكوليسترول في الدم",
        },
    },
    "asthma": {
        "sctid": "195967001",
        "icd11": "CA23",
        "plain_en": "asthma (narrowed, sensitive airways)",
        "translations": {
            "en": "asthma (narrowed, sensitive airways)",
            "zh-Hans": "哮喘",
            "ms": "asma (lelah)",
            "ta": "ஆஸ்துமா",
            "es": "asma",
            "ar": "الربو",
        },
    },
    "copd": {
        "sctid": "13645005",
        "icd11": "CA22",
        "plain_en": "long-term blocked lung airflow (COPD)",
        "translations": {
            "en": "long-term blocked lung airflow (COPD)",
            "zh-Hans": "慢性阻塞性肺病",
            "ms": "penyakit paru-paru tersumbat kronik (COPD)",
            "ta": "நாள்பட்ட நுரையீரல் அடைப்பு நோய்",
            "es": "enfermedad pulmonar obstructiva crónica (EPOC)",
            "ar": "مرض الانسداد الرئوي المزمن",
        },
    },
    "gout": {
        "sctid": "90560007",
        "icd11": "FA25",
        "plain_en": "gout (painful joint swelling from uric acid)",
        "translations": {
            "en": "gout (painful joint swelling from uric acid)",
            "zh-Hans": "痛风",
            "ms": "gout (bengkak sendi akibat asid urik)",
            "ta": "கீல்வாதம் (யூரிக் அமில மூட்டு வலி)",
            "es": "gota",
            "ar": "النقرس",
        },
    },
    "anemia": {
        "sctid": "271737000",
        "icd11": "3A00",
        "plain_en": "low red blood cells (anemia)",
        "translations": {
            "en": "low red blood cells (anemia)",
            "zh-Hans": "贫血",
            "ms": "anemia (kurang sel darah merah)",
            "ta": "இரத்த சோகை",
            "es": "anemia",
            "ar": "فقر الدم",
        },
    },
    "osteoarthritis": {
        "sctid": "396275006",
        "icd11": "FA00",
        "plain_en": "wear-and-tear joint arthritis",
        "translations": {
            "en": "wear-and-tear joint arthritis",
            "zh-Hans": "骨关节炎",
            "ms": "osteoartritis (haus sendi)",
            "ta": "மூட்டுத் தேய்மான வாதம்",
            "es": "osteoartritis",
            "ar": "خشونة المفاصل",
        },
    },
    "fatty liver disease": {
        "sctid": "197321007",
        "icd11": "DB92",
        "plain_en": "extra fat built up in the liver",
        "translations": {
            "en": "extra fat built up in the liver",
            "zh-Hans": "脂肪肝",
            "ms": "hati berlemak",
            "ta": "கொழுப்பு கல்லீரல் நோய்",
            "es": "hígado graso",
            "ar": "الكبد الدهني",
        },
    },
    "dehydration": {
        "sctid": "34095006",
        "icd11": "5C70.0",
        "plain_en": "too little water in the body (dehydration)",
        "translations": {
            "en": "too little water in the body (dehydration)",
            "zh-Hans": "脱水（体内水分不足）",
            "ms": "dehidrasi (kekurangan air dalam badan)",
            "ta": "நீரிழப்பு",
            "es": "deshidratación",
            "ar": "الجفاف",
        },
    },
    "anticoagulant": {
        "sctid": "372862008",
        "icd11": "XM14T3",
        "plain_en": "blood-thinning medicine",
        "translations": {
            "en": "blood-thinning medicine",
            "zh-Hans": "抗凝药（稀释血液的药物）",
            "ms": "ubat pencair darah",
            "ta": "இரத்த உறைவு தடுப்பு மருந்து",
            "es": "medicamento anticoagulante (diluyente de la sangre)",
            "ar": "دواء مميع للدم",
        },
    },
}

MEDLINEPLUS_CONNECT_URL = "https://connect.medlineplus.gov/service"
SNOMED_CT_OID = "2.16.840.1.113883.6.96"


async def _fetch_medlineplus_connect_by_sctid(
    client: httpx.AsyncClient,
    sctid: str,
    lang: str = "en",
) -> dict[str, str] | None:
    """Queries NIH MedlinePlus Connect JSON service using official SNOMED CT OID 2.16.840.1.113883.6.96."""
    try:
        r = await client.get(
            MEDLINEPLUS_CONNECT_URL,
            params={
                "mainSearchCriteria.v.cs": SNOMED_CT_OID,
                "mainSearchCriteria.v.c": sctid,
                "informationRecipient.languageCode.c": lang,
                "knowledgeResponseType": "application/json",
            },
        )
        if r.status_code == 200:
            feed = r.json().get("feed", {})
            entries = feed.get("entry", [])
            if entries:
                first = entries[0]
                title = (first.get("title") or {}).get("_value", "")
                links = first.get("link") or []
                href = links[0].get("href", "") if links else ""
                if title:
                    return {"medlineplus_title": title, "medlineplus_url": href}
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.debug("MedlinePlus Connect lookup skipped for %s: %s", sctid, exc)
    return None


async def resolve_ontology_glossary(
    medical_terms: list[str],
    target_locales: list[str] | None = None,
    query_medlineplus_live: bool = False,
) -> dict[str, Any]:
    """Maps medical terms to locked SNOMED CT / WHO ICD-11 tokens and verified target-language terms."""
    locales = target_locales or ["en", "zh-Hans", "ms", "ta", "es", "ar"]
    resolved: dict[str, Any] = {}
    unmapped: list[str] = []

    for term in medical_terms:
        key = term.strip().lower()
        entry = CORE_ONTOLOGY_REGISTRY.get(key)
        if entry:
            concept_id = f"SCTID_{entry['sctid']}"
            token = f"[[TERM:{concept_id}]]"
            resolved[term] = {
                "token": token,
                "concept_id": concept_id,
                "sctid": entry["sctid"],
                "icd11": entry["icd11"],
                "plain_en": entry["plain_en"],
                "localized": {loc: entry["translations"].get(loc, entry["plain_en"]) for loc in locales},
            }
        else:
            unmapped.append(term)

    if query_medlineplus_live:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Enrich matched SNOMED CT entries via MedlinePlus Connect JSON API
            for term, info in resolved.items():
                if sctid := info.get("sctid"):
                    en_meta = await _fetch_medlineplus_connect_by_sctid(client, sctid, "en")
                    if en_meta:
                        info["medlineplus_en"] = en_meta
                    if "es" in locales:
                        es_meta = await _fetch_medlineplus_connect_by_sctid(client, sctid, "es")
                        if es_meta:
                            info["medlineplus_es"] = es_meta

            # Fallback search for unmapped terms
            for term in unmapped:
                try:
                    r = await client.get(
                        "https://wsearch.nlm.nih.gov/ws/query",
                        params={"db": "healthTopics", "term": term, "retmax": 1},
                    )
                    if r.status_code == 200 and "<document" in r.text:
                        resolved[term] = {
                            "token": f"[[TERM:MPLUS_{term.upper().replace(' ', '_')}]]",
                            "source": "MedlinePlus Web Service",
                            "plain_en": term,
                            "localized": {loc: term for loc in locales},
                        }
                except (httpx.HTTPError, ValueError) as exc:
                    logger.debug("MedlinePlus web fallback skipped for %s: %s", term, exc)

    return {
        "resolved": resolved,
        "unmapped_terms": [t for t in unmapped if t not in resolved],
        "instructions": (
            "Keep [[TERM:...]] tokens intact during translation, then hydrate with localized strings "
            "so clinical concepts are never mistranslated word-for-word."
        ),
    }
