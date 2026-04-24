# settings.py  —  Weiterbildung Scrapy project

BOT_NAME = "Weiterbildung"

SPIDER_MODULES = ["Weiterbildung.spiders"]
NEWSPIDER_MODULE = "Weiterbildung.spiders"

# ── Politeness ────────────────────────────────────────────────────────────────
ROBOTSTXT_OBEY = False
DOWNLOAD_DELAY = 0.5
CONCURRENT_REQUESTS = 4
CONCURRENT_REQUESTS_PER_DOMAIN = 4

# ── Pipelines ─────────────────────────────────────────────────────────────────
ITEM_PIPELINES = {
    "Weiterbildung.pipelines.DeduplicationPipeline": 100,
    "Weiterbildung.pipelines.XlsxExportPipeline":    200,
}

# ── Misc ──────────────────────────────────────────────────────────────────────
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
LOG_LEVEL = "INFO"