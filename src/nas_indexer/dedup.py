from .config import Settings
from .db import Database


def run_dedup(settings=None, table="photos"):
    settings = settings or Settings()
    db = Database(settings)
    pairs = db.find_duplicate_pairs(table, settings.dedup_threshold)
    for id_a, path_a, id_b, path_b, dist in pairs:
        db.mark_duplicate(table, id_b, id_a)
    return [
        {"keep": path_a, "duplicate": path_b, "distance": round(dist, 6)}
        for id_a, path_a, id_b, path_b, dist in pairs
    ]
