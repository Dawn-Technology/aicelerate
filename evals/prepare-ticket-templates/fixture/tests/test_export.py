from src.export import ExportService
def test_small_export():
    class Store:
        def rows(self, report_id, page, size): return [(1, 2)] if page == 1 else []
    class User: role = "finance"
    assert ExportService(Store()).to_csv(1, User()) == "1,2"
