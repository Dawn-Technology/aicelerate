"""Report export for the finance screen."""
PAGE_SIZE = 1000


class ExportService:
    def __init__(self, store):
        self.store = store

    def to_csv(self, report_id, user):
        if user.role != "finance":
            raise PermissionError("finance only")
        rows = self.store.rows(report_id, page=1, size=PAGE_SIZE)
        return "\n".join(",".join(map(str, r)) for r in rows)
