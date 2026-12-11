import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datetime import date, timedelta
import random
from app.database import SessionLocal, Base, engine
from app.models import MenuItem, SalesRecord, ProductionRecord, WasteRecord, ForecastPrediction, ForecastRun

Base.metadata.create_all(bind=engine)
db = SessionLocal()
db.query(ForecastPrediction).delete()
db.query(ForecastRun).delete()
db.query(WasteRecord).delete()
db.query(ProductionRecord).delete()
db.query(SalesRecord).delete()
db.query(MenuItem).delete()
items = [
    MenuItem(name="Vegetable Rice", category="Main", default_unit="portion", cost_per_portion=2.5),
    MenuItem(name="Tomato Soup", category="Soup", default_unit="bowl", cost_per_portion=1.2),
    MenuItem(name="Garden Salad", category="Side", default_unit="portion", cost_per_portion=1.8),
]
db.add_all(items)
db.flush()
random.seed(42)
for day_offset in range(30):
    d = date.today() - timedelta(days=29-day_offset)
    for item in items:
        base = {"Vegetable Rice": 45, "Tomato Soup": 30, "Garden Salad": 24}[item.name]
        sold = max(5, int(base + random.randint(-8, 10)))
        prepared = sold + random.randint(3, 9)
        wasted = max(0, prepared - sold)
        db.add(SalesRecord(menu_item_id=item.id, quantity_sold=sold, record_date=d, service_period="lunch"))
        db.add(ProductionRecord(menu_item_id=item.id, quantity_planned=prepared, quantity_prepared=prepared, record_date=d, service_period="lunch"))
        if wasted:
            db.add(WasteRecord(menu_item_id=item.id, quantity_wasted=wasted, reason="Overproduction", record_date=d, unit="portion"))
db.commit()
print("Seeded 3 menu items and 30 days of demo records.")
