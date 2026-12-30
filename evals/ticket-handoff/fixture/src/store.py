"""Users and stored reports, kept in memory."""
from dataclasses import dataclass


@dataclass
class User:
    role: str
    team: str = ""


class Store:
    def __init__(self, reports):
        self.reports = reports  # id -> {"team": name, "rows": [tuple, ...]}

    def rows(self, report_id, page, size):
        start = (page - 1) * size
        return self.reports[report_id]["rows"][start:start + size]

    def team(self, report_id):
        return self.reports[report_id]["team"]
