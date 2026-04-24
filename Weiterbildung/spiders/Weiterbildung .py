# """
# Weiterbildung_.py  —  place in  Weiterbildung/spiders/
# Run: scrapy crawl weiterbildung

# KEY FIX: The API requires sw parameter to be DOUBLE URL-encoded.
# - sw value must first be URL-encoded (spaces->%20, commas->%2C, umlauts->%C3%xx)
# - Then that encoded string is encoded again (% -> %25)
# - This is confirmed by the working API URLs provided
# """

# import scrapy
# from urllib.parse import quote

# BASE_API = "https://rest.mein-now.de/now-prod/suche/pc/v1"

# HEADERS = {
#     "accept":          "application/json, text/plain, */*",
#     "accept-language": "en-US,en;q=0.9",
#     "origin":          "https://mein-now.de",
#     "user-agent": (
#         "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#         "AppleWebKit/537.36 (KHTML, like Gecko) "
#         "Chrome/147.0.0.0 Safari/537.36"
#     ),
#     "x-api-key":       "infosysbub-nowsuche",
#     "sec-fetch-dest":  "empty",
#     "sec-fetch-mode":  "cors",
#     "sec-fetch-site":  "same-site",
# }


# def build_angebote_url(sw: str, page: int) -> str:
#     """
#     Build the bildungsangebot URL with double-encoded sw parameter.
#     The API expects sw to be URL-encoded first, then encoded again.
#     e.g. "Architektur - allgemein" -> sw=Architektur%2520-%2520allgemein
#     """
#     # Step 1: URL-encode the sw name fully
#     sw_encoded = quote(sw, safe='')
#     # Step 2: URL-encode that result (so % becomes %25)
#     sw_double  = quote(sw_encoded, safe='')
#     return (
#         f"{BASE_API}/bildungsangebot"
#         f"?ortsunabhaengig=false&page={page}&sw={sw_double}&ute=false&dac=false"
#     )


# class WeiterbildungSpider(scrapy.Spider):
#     name = "weiterbildung"

#     custom_settings = {
#         "DOWNLOAD_DELAY":                  0.2,
#         "CONCURRENT_REQUESTS":             8,
#         "CONCURRENT_REQUESTS_PER_DOMAIN":  8,
#         "AUTOTHROTTLE_ENABLED":            True,
#         "AUTOTHROTTLE_START_DELAY":        0.2,
#         "AUTOTHROTTLE_MAX_DELAY":          10,
#         "AUTOTHROTTLE_TARGET_CONCURRENCY": 6,
#         "ROBOTSTXT_OBEY":                  False,
#         "LOG_LEVEL":                       "INFO",
#         "RETRY_TIMES":                     5,
#         "RETRY_HTTP_CODES":                [429, 500, 502, 503, 504],
#     }

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         # Global dedup: (name.lower, address.lower, phone)
#         self._seen: set = set()

#     # ── Level 1 ───────────────────────────────────────────────────────────────
#     def start_requests(self):
#         yield scrapy.Request(
#             f"{BASE_API}/themenfeld?ute=false",
#             headers=HEADERS,
#             callback=self.parse_themenfelder,
#         )

#     def parse_themenfelder(self, response):
#         themenfelder = response.json()
#         self.logger.info(f"Found {len(themenfelder)} Themenfelder")
#         for tf in themenfelder:
#             code = tf["codenr"].replace(" ", "%20")
#             yield scrapy.Request(
#                 f"{BASE_API}/themenfeld/{code}/schwerpunkte",
#                 headers=HEADERS,
#                 callback=self.parse_schwerpunkte,
#                 meta={
#                     "themenfeld_name": tf["kurzBezeichnungNeutral"],
#                     "themenfeld_code": tf["codenr"],
#                 },
#             )

#     # ── Level 2 ───────────────────────────────────────────────────────────────
#     def parse_schwerpunkte(self, response):
#         schwerpunkte = response.json()
#         meta = response.meta
#         self.logger.info(
#             f"  [{meta['themenfeld_name']}] -> {len(schwerpunkte)} Schwerpunkte"
#         )
#         for sp in schwerpunkte:
#             code = sp["codenr"].replace(" ", "%20")
#             yield scrapy.Request(
#                 f"{BASE_API}/themenfeld/{code}/spezialisierungen",
#                 headers=HEADERS,
#                 callback=self.parse_spezialisierungen,
#                 meta={
#                     **meta,
#                     "schwerpunkt_name": sp["kurzBezeichnungNeutral"],
#                     "schwerpunkt_code": sp["codenr"],
#                 },
#             )

#     # ── Level 3 ───────────────────────────────────────────────────────────────
#     def parse_spezialisierungen(self, response):
#         spezialisierungen = response.json()
#         meta = response.meta

#         if spezialisierungen:
#             for sz in spezialisierungen:
#                 new_meta = {
#                     **meta,
#                     "spezialisierung_name": sz["kurzBezeichnungNeutral"],
#                     "spezialisierung_code": sz["codenr"],
#                     "sw": sz["kurzBezeichnungNeutral"],
#                 }
#                 yield from self._page_request(new_meta, page=0)
#         else:
#             new_meta = {
#                 **meta,
#                 "spezialisierung_name": "",
#                 "spezialisierung_code": "",
#                 "sw": meta["schwerpunkt_name"],
#             }
#             yield from self._page_request(new_meta, page=0)

#     # ── Level 4 ───────────────────────────────────────────────────────────────
#     def _page_request(self, meta, page: int):
#         url = build_angebote_url(meta["sw"], page)
#         yield scrapy.Request(
#             url,
#             headers=HEADERS,
#             callback=self.parse_bildungsangebote,
#             meta={**meta, "page": page},
#             dont_filter=False,
#         )

#     def parse_bildungsangebote(self, response):
#         data         = response.json()
#         page_info    = data.get("page", {})
#         total_pages  = page_info.get("totalPages", 1)
#         current_page = page_info.get("number", 0)
#         total_elem   = page_info.get("totalElements", 0)
#         meta         = response.meta

#         offers = data.get("_embedded", {}).get("bildungsangebotDTOList", [])

#         self.logger.info(
#             f"  sw={meta['sw']!r}  page {current_page+1}/{total_pages}"
#             f"  ({total_elem} total)"
#         )

#         for offer in offers:
#             anb   = offer.get("bildungsanbieter", {})
#             name  = (anb.get("name") or "").strip()
#             addr  = anb.get("adresse", {})
#             addr_str = (
#                 f"{addr.get('strasse','')}, "
#                 f"{addr.get('plz','')} {addr.get('ort','')}"
#             ).strip(", ")
#             phone = (anb.get("telefon") or "").strip()

#             dedup_key = (name.lower(), addr_str.lower(), phone)
#             if dedup_key in self._seen:
#                 continue
#             self._seen.add(dedup_key)

#             termine = offer.get("termine", [])
#             if not termine:
#                 continue
#             tid = termine[0].get("id")
#             if not tid:
#                 continue

#             yield scrapy.Request(
#                 f"{BASE_API}/bildungsangebot/{tid}",
#                 headers=HEADERS,
#                 callback=self.parse_detail,
#                 meta={
#                     **meta,
#                     "angebot_titel":    offer.get("titel", ""),
#                     "bildungsanbieter": anb,
#                 },
#             )

#         # Follow ALL pages — no cap
#         if current_page + 1 < total_pages:
#             yield from self._page_request(meta, page=current_page + 1)

#     # ── Level 5 ───────────────────────────────────────────────────────────────
#     def parse_detail(self, response):
#         detail = response.json()
#         meta   = response.meta

#         angebot          = detail.get("angebot", {})
#         bildungsanbieter = (
#             angebot.get("bildungsanbieter")
#             or meta.get("bildungsanbieter", {})
#         )

#         name         = bildungsanbieter.get("name", "")
#         addr         = bildungsanbieter.get("adresse", {})
#         full_address = (
#             f"{addr.get('strasse', '')}, "
#             f"{addr.get('plz', '')} {addr.get('ort', '')}"
#         ).strip(", ")
#         telefon    = bildungsanbieter.get("telefon", "")
#         email_prov = bildungsanbieter.get("email", "")
#         homepage   = bildungsanbieter.get("homepage", "") or angebot.get("link", "")

#         ap_list        = detail.get("ansprechpartner", [])
#         contact_person = contact_email = contact_phone = ""
#         if ap_list:
#             ap             = ap_list[0]
#             contact_person = ap.get("nachname", "")
#             contact_email  = ap.get("email", "")
#             contact_phone  = ap.get("telefonDurchwahl", "")

#         emails = "  ".join(filter(None, dict.fromkeys([email_prov, contact_email])))
#         phone  = contact_phone or telefon

#         yield {
#             "Weiterbildungsziel": "Ich möchte mein Wissen erweitern",
#             "Themenfeld":         meta.get("themenfeld_name", ""),
#             "Schwerpunkt":        meta.get("schwerpunkt_name", ""),
#             "Spezialisierung":    meta.get("spezialisierung_name", ""),
#             "Search Word (sw)":   meta.get("sw", ""),
#             "Termin ID":          detail.get("id", ""),
#             "Name":               name,
#             "Address":            full_address,
#             "Phone Number":       phone,
#             "Email":              emails,
#             "Website URL":        homepage,
#             "Contact Person":     contact_person,
#             "Approval Date":      "",
#         }


"""
Weiterbildung_.py  —  place in  Weiterbildung/spiders/
Run: scrapy crawl weiterbildung

KEY CHANGES vs previous version:
  1. NO detail endpoint calls — all data extracted directly from the list response.
     The /bildungsangebot/{id} endpoint returns 403 ~8% of the time, losing records.
     Every field we need (name, address, phone, email, contact, homepage) is already
     present inside each termin object in the list response.

  2. ALL termine per offer are iterated (not just termine[0]).
     Each termin is a unique course instance (different date/location/format).

  3. Dedup by termin UUID only (spider-level).
     Pipeline DeduplicationPipeline is disabled via custom_settings — it uses
     (name, address, phone) granularity which wrongly drops valid records that
     share the same provider but have different courses.
"""

import scrapy
from urllib.parse import quote

BASE_API = "https://rest.mein-now.de/now-prod/suche/pc/v1"

HEADERS = {
    "accept":          "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9",
    "origin":          "https://mein-now.de",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/147.0.0.0 Safari/537.36"
    ),
    "x-api-key":       "infosysbub-nowsuche",
    "sec-fetch-dest":  "empty",
    "sec-fetch-mode":  "cors",
    "sec-fetch-site":  "same-site",
}


def build_angebote_url(sw: str, page: int) -> str:
    sw_encoded = quote(sw, safe='')
    sw_double  = quote(sw_encoded, safe='')
    return (
        f"{BASE_API}/bildungsangebot"
        f"?ortsunabhaengig=false&page={page}&sw={sw_double}&ute=false&dac=false"
    )


class WeiterbildungSpider(scrapy.Spider):
    name = "weiterbildung"

    custom_settings = {
        "DOWNLOAD_DELAY":                  0.3,
        "CONCURRENT_REQUESTS":             8,
        "CONCURRENT_REQUESTS_PER_DOMAIN":  8,
        "AUTOTHROTTLE_ENABLED":            True,
        "AUTOTHROTTLE_START_DELAY":        0.3,
        "AUTOTHROTTLE_MAX_DELAY":          10,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 6,
        "ROBOTSTXT_OBEY":                  False,
        "LOG_LEVEL":                       "INFO",
        "RETRY_TIMES":                     5,
        "RETRY_HTTP_CODES":                [429, 500, 502, 503, 504],
        # Disable the (name, address, phone) pipeline dedup — wrong granularity.
        # We dedup by termin UUID here in the spider instead.
        "ITEM_PIPELINES": {
            "Weiterbildung.pipelines.XlsxExportPipeline": 200,
        },
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dedup by termin UUID — each UUID is one unique course/date/location
        self._seen_termins: set = set()

    # ── Level 1: Themenfelder ─────────────────────────────────────────────────
    def start_requests(self):
        yield scrapy.Request(
            f"{BASE_API}/themenfeld?ute=false",
            headers=HEADERS,
            callback=self.parse_themenfelder,
        )

    def parse_themenfelder(self, response):
        themenfelder = response.json()
        self.logger.info(f"Found {len(themenfelder)} Themenfelder")
        for tf in themenfelder:
            code = tf["codenr"].replace(" ", "%20")
            yield scrapy.Request(
                f"{BASE_API}/themenfeld/{code}/schwerpunkte",
                headers=HEADERS,
                callback=self.parse_schwerpunkte,
                meta={
                    "themenfeld_name": tf["kurzBezeichnungNeutral"],
                    "themenfeld_code": tf["codenr"],
                },
            )

    # ── Level 2: Schwerpunkte ─────────────────────────────────────────────────
    def parse_schwerpunkte(self, response):
        schwerpunkte = response.json()
        meta = response.meta
        self.logger.info(
            f"  [{meta['themenfeld_name']}] -> {len(schwerpunkte)} Schwerpunkte"
        )
        for sp in schwerpunkte:
            code = sp["codenr"].replace(" ", "%20")
            yield scrapy.Request(
                f"{BASE_API}/themenfeld/{code}/spezialisierungen",
                headers=HEADERS,
                callback=self.parse_spezialisierungen,
                meta={
                    **meta,
                    "schwerpunkt_name": sp["kurzBezeichnungNeutral"],
                    "schwerpunkt_code": sp["codenr"],
                },
            )

    # ── Level 3: Spezialisierungen ────────────────────────────────────────────
    def parse_spezialisierungen(self, response):
        spezialisierungen = response.json()
        meta = response.meta

        if spezialisierungen:
            for sz in spezialisierungen:
                new_meta = {
                    **meta,
                    "spezialisierung_name": sz["kurzBezeichnungNeutral"],
                    "spezialisierung_code": sz["codenr"],
                    "sw": sz["kurzBezeichnungNeutral"],
                }
                yield from self._page_request(new_meta, page=0)
        else:
            new_meta = {
                **meta,
                "spezialisierung_name": "",
                "spezialisierung_code": "",
                "sw": meta["schwerpunkt_name"],
            }
            yield from self._page_request(new_meta, page=0)

    # ── Level 4: Bildungsangebote pages ──────────────────────────────────────
    def _page_request(self, meta, page: int):
        url = build_angebote_url(meta["sw"], page)
        yield scrapy.Request(
            url,
            headers=HEADERS,
            callback=self.parse_bildungsangebote,
            meta={**meta, "page": page},
            dont_filter=False,
        )

    def parse_bildungsangebote(self, response):
        data         = response.json()
        page_info    = data.get("page", {})
        total_pages  = page_info.get("totalPages", 1)
        current_page = page_info.get("number", 0)
        total_elem   = page_info.get("totalElements", 0)
        meta         = response.meta

        offers = data.get("_embedded", {}).get("bildungsangebotDTOList", [])

        self.logger.info(
            f"  sw={meta['sw']!r}  page {current_page+1}/{total_pages}"
            f"  ({total_elem} total, {len(offers)} offers this page)"
        )

        for offer in offers:
            anb      = offer.get("bildungsanbieter", {})
            homepage = anb.get("homepage", "") or offer.get("link", "")

            # Provider-level fields (used as fallbacks when termin has no contact)
            anb_name  = (anb.get("name") or "").strip()
            anb_addr  = anb.get("adresse", {})
            anb_addr_str = (
                f"{anb_addr.get('strasse', '')}, "
                f"{anb_addr.get('plz', '')} {anb_addr.get('ort', '')}"
            ).strip(", ")
            anb_phone = (anb.get("telefon") or "").strip()
            anb_email = (anb.get("email") or "").strip()

            termine = offer.get("termine", [])
            if not termine:
                continue

            # ── One record per termin ─────────────────────────────────────
            for termin in termine:
                tid = termin.get("id")
                if not tid:
                    continue

                # Spider-level dedup by termin UUID
                if tid in self._seen_termins:
                    continue
                self._seen_termins.add(tid)

                # Termin address (often a different location from provider HQ)
                t_addr = termin.get("adresse", {})
                if t_addr and (t_addr.get("strasse") or t_addr.get("ort")):
                    full_address = (
                        f"{t_addr.get('strasse', '')}, "
                        f"{t_addr.get('plz', '')} {t_addr.get('ort', '')}"
                    ).strip(", ")
                else:
                    full_address = anb_addr_str

                # Contact from termin ansprechpartner (already in list response)
                ap_list        = termin.get("ansprechpartner", [])
                contact_person = contact_email = contact_phone = ""
                if ap_list:
                    ap             = ap_list[0]
                    vorname        = (ap.get("vorname") or "").strip()
                    nachname       = (ap.get("nachname") or "").strip()
                    contact_person = f"{vorname} {nachname}".strip()
                    contact_email  = (ap.get("email") or "").strip()
                    contact_phone  = (ap.get("telefonDurchwahl") or "").strip()

                # Merge emails deduped
                emails = "  ".join(
                    filter(None, dict.fromkeys([anb_email, contact_email]))
                )
                phone = contact_phone or anb_phone

                yield {
                    "Weiterbildungsziel": "Ich möchte mein Wissen erweitern",
                    "Themenfeld":         meta.get("themenfeld_name", ""),
                    "Schwerpunkt":        meta.get("schwerpunkt_name", ""),
                    "Spezialisierung":    meta.get("spezialisierung_name", ""),
                    "Search Word (sw)":   meta.get("sw", ""),
                    "Termin ID":          tid,
                    "Name":               anb_name,
                    "Address":            full_address,
                    "Phone Number":       phone,
                    "Email":              emails,
                    "Website URL":        homepage,
                    "Contact Person":     contact_person,
                    "Approval Date":      "",
                }

        # Follow all pages
        if current_page + 1 < total_pages:
            yield from self._page_request(meta, page=current_page + 1)