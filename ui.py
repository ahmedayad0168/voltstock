import os

import httpx
from nicegui import ui

API = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
client = httpx.Client(timeout=10)

COLUMNS = [
    {"name": "id",          "label": "ID",          "field": "id",          "align": "left",  "sortable": True},
    {"name": "name",        "label": "Name",        "field": "name",        "align": "left",  "sortable": True},
    {"name": "category",    "label": "Category",    "field": "category",    "align": "left"},
    {"name": "price",       "label": "Price $",     "field": "price",       "align": "right", "sortable": True},
    {"name": "quantity",    "label": "Stock",       "field": "quantity",    "align": "right", "sortable": True},
    {"name": "description", "label": "Description", "field": "description", "align": "left"},
]


def api(method, path, **kwargs):
    """Call the API. Returns (ok, data_or_error_message)."""
    try:
        r = client.request(method, f"{API}{path}", **kwargs)
    except httpx.HTTPError:
        return False, "Cannot reach API. Is app.py running?"
    if r.status_code < 400:
        return True, (r.json() if r.content else None)
    try:
        return False, r.json().get("detail", r.text)
    except ValueError:
        return False, r.text


@ui.page("/")
def index():
    ui.label("⚡ VoltStock — Electronics Inventory").classes("text-h4 q-mb-md")
    stats_row = ui.row().classes("gap-4 q-mb-md")

    with ui.row().classes("items-end gap-4"):
        search   = ui.input("Search name", placeholder="e.g. ESP32").props("clearable").classes("w-52")
        category = ui.input("Category", placeholder="e.g. Sensor").props("clearable").classes("w-52")
        low_only = ui.checkbox("Low stock only (≤ 5)")

    table = ui.table(columns=COLUMNS, rows=[], row_key="id", selection="single").classes("w-full q-mt-md")

    def refresh_stats():
        ok, data = api("GET", "/stats")
        stats_row.clear()
        with stats_row:
            if ok:
                for title, val in [("Components", data["total_components"]),
                                   ("Units", data["total_units"]),
                                   ("Stock value $", data["stock_value"]),
                                   ("Low stock", data["low_stock_count"])]:
                    with ui.card().classes("w-36"):
                        ui.label(title).classes("text-caption")
                        ui.label(str(val)).classes("text-h5")
            else:
                ui.label(data).classes("text-negative")

    def refresh_table():
        if low_only.value:
            ok, data = api("GET", "/components/low-stock")
        else:
            params = {}
            if search.value:   params["search"] = search.value
            if category.value: params["category"] = category.value
            ok, data = api("GET", "/components", params=params)
        if ok:
            table.rows = data
        else:
            ui.notify(data, type="negative")
        refresh_stats()

    # ----- add / edit dialog -----
    with ui.dialog() as form_dialog, ui.card().classes("w-96"):
        ui.label("Component").classes("text-h6")
        f_name  = ui.input("Name *")
        f_cat   = ui.input("Category *")
        f_price = ui.number("Price ($) *", min=0, step=0.01)
        f_qty   = ui.number("Quantity *", min=0, step=1)
        f_desc  = ui.textarea("Description").props("rows=2")
        editing = {"id": None}

        def save():
            payload = {"name": f_name.value, "category": f_cat.value,
                       "price": f_price.value, "quantity": int(f_qty.value or 0),
                       "description": f_desc.value or None}
            if editing["id"] is None:
                ok, msg = api("POST", "/components", json=payload)
            else:
                ok, msg = api("PUT", f"/components/{editing['id']}", json=payload)
            if ok:
                ui.notify("Saved", type="positive")
                form_dialog.close(); refresh_table()
            else:
                ui.notify(str(msg), type="negative")
        ui.button("Save", on_click=save).classes("q-mt-md")

    def open_add():
        editing["id"] = None
        f_name.value = f_cat.value = f_desc.value = ""
        f_price.value = f_qty.value = None
        form_dialog.open()

    def open_edit():
        if not table.selected:
            ui.notify("Select a row first", type="warning"); return
        row = table.selected[0]
        editing["id"] = row["id"]
        f_name.value, f_cat.value = row["name"], row["category"]
        f_price.value, f_qty.value = float(row["price"]), row["quantity"]
        f_desc.value = row.get("description") or ""
        form_dialog.open()

    # ----- restock dialog -----
    with ui.dialog() as restock_dialog, ui.card().classes("w-72"):
        ui.label("Restock selected component").classes("text-h6")
        r_qty = ui.number("Add quantity", min=1, step=1, value=1)

        def do_restock():
            ok, msg = api("POST", f"/components/{table.selected[0]['id']}/restock",
                          json={"quantity": int(r_qty.value)})
            if ok:
                ui.notify("Restocked", type="positive")
                restock_dialog.close(); refresh_table()
            else:
                ui.notify(str(msg), type="negative")
        ui.button("Add stock", on_click=do_restock).classes("q-mt-md")

    def open_restock():
        if not table.selected:
            ui.notify("Select a row first", type="warning"); return
        restock_dialog.open()

    def delete_selected():
        if not table.selected:
            ui.notify("Select a row first", type="warning"); return
        row = table.selected[0]
        ok, msg = api("DELETE", f"/components/{row['id']}")
        if ok:
            ui.notify(f"Deleted '{row['name']}'", type="info"); refresh_table()
        else:
            ui.notify(str(msg), type="negative")

    with ui.row().classes("q-mt-md gap-2"):
        ui.button("Add",     icon="add",         on_click=open_add)
        ui.button("Edit",    icon="edit",        on_click=open_edit).props("color=orange")
        ui.button("Restock", icon="inventory_2", on_click=open_restock).props("color=green")
        ui.button("Delete",  icon="delete",      on_click=delete_selected).props("color=negative")
        ui.button("Refresh", icon="refresh",     on_click=refresh_table).props("flat")

    search.on_value_change(refresh_table)
    category.on_value_change(refresh_table)
    low_only.on_value_change(refresh_table)
    refresh_table()


ui.run(
    host=os.getenv("UI_HOST", "127.0.0.1"),
    port=int(os.getenv("PORT", "8080")),
    title="VoltStock",
    reload=False,
    show=os.getenv("UI_OPEN_BROWSER", "false").lower() in {"1", "true", "yes"},
    storage_secret=os.getenv("UI_STORAGE_SECRET") or None,
)
