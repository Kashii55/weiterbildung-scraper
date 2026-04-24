# pipelines.py  —  Weiterbildung Scrapy project
# Dedup by (Name, Address, Phone) — pipeline is backup safety net.
# Primary dedup is already done in the spider before firing detail requests.

from scrapy.exceptions import DropItem

OUTPUT_FILE = "weiterbildung_scraped.xlsx"

COLUMNS = [
    "Weiterbildungsziel", "Themenfeld", "Schwerpunkt", "Spezialisierung",
    "Search Word (sw)", "Termin ID", "Name", "Address", "Phone Number",
    "Email", "Website URL", "Contact Person", "Approval Date",
]


class DeduplicationPipeline:
    """Secondary dedup safety net on (Name, Address, Phone Number)."""

    def open_spider(self, spider):
        self._seen: set = set()

    def process_item(self, item, spider):
        key = (
            (item.get("Name") or "").strip().lower(),
            (item.get("Address") or "").strip().lower(),
            (item.get("Phone Number") or "").strip(),
        )
        if key in self._seen:
            raise DropItem(f"Duplicate: {item.get('Name')!r}")
        self._seen.add(key)
        return item


class XlsxExportPipeline:
    def open_spider(self, spider):
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        self.wb = openpyxl.Workbook()
        self.ws = self.wb.active
        self.ws.title = "Weiterbildung Data"
        self._count = 0
        self._row   = 2

        hdr_font  = Font(bold=True, color="FFFFFF")
        hdr_fill  = PatternFill("solid", fgColor="2E4057")
        hdr_align = Alignment(horizontal="center", wrap_text=True)
        for col_idx, col_name in enumerate(COLUMNS, start=1):
            cell = self.ws.cell(row=1, column=col_idx, value=col_name)
            cell.font      = hdr_font
            cell.fill      = hdr_fill
            cell.alignment = hdr_align

    def process_item(self, item, spider):
        for col_idx, col_name in enumerate(COLUMNS, start=1):
            self.ws.cell(row=self._row, column=col_idx, value=item.get(col_name, ""))
        self._row   += 1
        self._count += 1
        if self._count % 500 == 0:
            spider.logger.info(f"→ {self._count} unique records written …")
        return item

    def close_spider(self, spider):
        for col in self.ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            self.ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)
        self.wb.save(OUTPUT_FILE)
        spider.logger.info(f"\n✅  Done — {self._count} unique records saved to: {OUTPUT_FILE}")