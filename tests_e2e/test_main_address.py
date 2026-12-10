"""The customer's own address is offered, and preselected, as Sold To, Ship To and Bill To."""
import pytest

from .config import BASE_URL, TIMEOUT, unique_suffix
from .helpers import api_session, call_kw, cleanup_model

PREFIX = "E2E-ADR"
CUSTOMER, ORDER, MAIN = "sales.customer", "sales.sales_order", "Main Address"
ADDRESSES = {"sold_to_id": ("sales.sold_to", "sold_name", "Head Office"),
             "ship_to_id": ("sales.ship_to", "ship_name", "Warehouse"),
             "bill_to_id": ("sales.bill_to", "bill_name", "Finance Office")}


@pytest.fixture
def data():
    session, sfx = api_session(), unique_suffix()
    category = call_kw(session, "sales.cust_category", "search", args=[[]], kwargs={"limit": 1})[0]
    name = f"{PREFIX} Buyer {sfx}"
    customer = call_kw(session, CUSTOMER, "create", args=[{
        "customer_id": f"{PREFIX}-{sfx}", "customer_name": name, "cust_category": category,
        "email": f"adr-{sfx}@example.com", "address": "Jl. Utama 1", "postal_code": "12345",
        "sold_to_ids": [(0, 0, {"sold_name": "Head Office", "address": "Jl. Kantor 4"})],
        "ship_to_ids": [(0, 0, {"ship_name": "Warehouse", "address": "Jl. Gudang 2"})],
        "bill_to_ids": [(0, 0, {"bill_name": "Finance Office", "address": "Jl. Tagihan 3"})]}])
    yield {"session": session, "customer": customer, "name": name}
    cleanup_model(session, ORDER, [("customer_id", "=", customer)])
    cleanup_model(session, CUSTOMER, [("id", "=", customer)])


def _main(data, model):
    return call_kw(data["session"], model, "search_read",
                   args=[[("customer_id", "=", data["customer"]), ("is_main", "=", True)],
                         ["address", "postal_code"]])


def test_main_address_is_listed_first_and_preselected(logged_in_page, data):
    page = logged_in_page
    ref = call_kw(data["session"], "ir.model.data", "search_read",
                  args=[[("module", "=", "sales"), ("name", "=", "quotation_action")], ["res_id"]])
    page.goto(f"{BASE_URL}/web#action={ref[0]['res_id']}&model={ORDER}&view_type=list", timeout=TIMEOUT)
    page.locator("button.o_list_button_add:visible").first.click()
    box = page.locator(".o_form_view div[name='customer_id'] input").first
    box.wait_for(timeout=TIMEOUT)
    box.fill(data["name"])
    page.locator(".o-autocomplete--dropdown-item", has_text=data["name"]).first.click()
    page.wait_for_timeout(2000)
    for field, (_model, _name, extra) in ADDRESSES.items():
        address = page.locator(f".o_form_view div[name='{field}'] input").first
        assert address.input_value() == MAIN
        address.click()
        page.wait_for_timeout(1500)
        options = [o.strip() for o in page.locator(".o-autocomplete--dropdown-item").all_inner_texts()]
        assert options[:2] == [MAIN, extra]
        page.keyboard.press("Escape")


def test_order_address_is_the_main_address(data):
    main = _main(data, "sales.sold_to")[0]["id"]
    order = call_kw(data["session"], ORDER, "create", args=[{"customer_id": data["customer"], "sold_to_id": main}])
    address = call_kw(data["session"], ORDER, "read", args=[[order], ["address"]])[0]["address"]
    assert address == "Jl. Utama 1, 12345"


def test_main_address_follows_the_customer(data):
    for model, _name, _extra in ADDRESSES.values():
        assert [(r["address"], r["postal_code"]) for r in _main(data, model)] == [("Jl. Utama 1", "12345")]
    call_kw(data["session"], CUSTOMER, "write", args=[[data["customer"]], {"address": "Jl. Baru 9"}])
    for model, _name, _extra in ADDRESSES.values():
        assert [(r["address"], r["postal_code"]) for r in _main(data, model)] == [("Jl. Baru 9", "12345")]


def test_customer_form_lists_only_the_extra_addresses(data):
    record = call_kw(data["session"], CUSTOMER, "read",
                     args=[[data["customer"]], ["sold_to_ids", "ship_to_ids", "bill_to_ids"]])[0]
    for field, (model, name, extra) in zip(("sold_to_ids", "ship_to_ids", "bill_to_ids"), ADDRESSES.values()):
        rows = call_kw(data["session"], model, "read", args=[record[field], [name]])
        assert [r[name] for r in rows] == [extra]


def test_every_customer_has_a_main_address(data):
    total = call_kw(data["session"], CUSTOMER, "search_count", args=[[]])
    for model, _name, _extra in ADDRESSES.values():
        assert call_kw(data["session"], model, "search_count", args=[[("is_main", "=", True)]]) == total
