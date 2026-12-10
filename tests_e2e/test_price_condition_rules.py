"""Price conditions: grids on the form, and what they allow on sales orders."""
import re
from datetime import datetime, timedelta

import pytest

from .config import BASE_URL, TIMEOUT, unique_suffix
from .helpers import api_session, call_kw, cleanup_model

PREFIX = "E2E-PCR"
CONDITION, CUSTOMER, PRODUCT, ORDER = (
    "sales.price_condition", "sales.customer", "sales.products", "sales.sales_order")


def _dt(days):
    return (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


@pytest.fixture
def data():
    """Customer with one valid condition, plus products that must stay hidden."""
    session, sfx = api_session(), unique_suffix()
    category = call_kw(session, "sales.cust_category", "search", args=[[]], kwargs={"limit": 1})[0]
    product_category = call_kw(session, "sales.product_category", "search", args=[[]], kwargs={"limit": 1})[0]

    def create(model, vals):
        return call_kw(session, model, "create", args=[vals])

    def customer(name):
        return create(CUSTOMER, {"customer_id": f"{PREFIX}-{name}-{sfx}", "customer_name": f"{PREFIX} {name} {sfx}",
                                 "email": f"{name.lower()}-{sfx}@example.com", "cust_category": category})

    def product(name):
        return create(PRODUCT, {"product_id": f"{PREFIX}-{name}-{sfx}", "product_name": f"{PREFIX} {name} {sfx}",
                                "product_category": product_category, "base_price": 50000})

    def condition(name, customers, rows, start=-1, end=30):
        return create(CONDITION, {
            "price_condition_id": f"{PREFIX}-{name}-{sfx}", "price_name": f"{PREFIX} {name}",
            "date_start": start and _dt(start), "date_end": end and _dt(end),
            "customer_ids": [(0, 0, {"customer_id": c}) for c in customers],
            "product_ids": [(0, 0, dict(zip(("product_id", "price", "discount", "min_quantity"), r))) for r in rows]})

    ids = {"session": session, "sfx": sfx}
    for n in ("Buyer", "Other", "Nobody"):
        ids[n] = customer(n)
    for n in ("Listed", "Tiered", "Open", "Expired", "Future", "Foreign", "Unlisted"):
        ids[n] = product(n)
    ids["valid"] = condition("valid", [ids["Buyer"]], [
        (ids["Listed"], 40000, 10, 1), (ids["Tiered"], 45000, 0, 5), (ids["Tiered"], 30000, 20, 10)])
    condition("open-ended", [ids["Buyer"]], [(ids["Open"], 0, 0, 1)], end=False)
    condition("expired", [ids["Buyer"]], [(ids["Expired"], 1, 0, 1)], start=-30, end=-1)
    condition("future", [ids["Buyer"]], [(ids["Future"], 1, 0, 1)], start=10, end=30)
    condition("foreign", [ids["Other"]], [(ids["Foreign"], 1, 0, 1)])
    yield ids
    cleanup_model(session, ORDER, [("customer_id.customer_name", "like", f"{PREFIX}%")])
    cleanup_model(session, CONDITION, [("price_condition_id", "like", f"{PREFIX}%")])
    cleanup_model(session, CUSTOMER, [("customer_name", "like", f"{PREFIX}%")])
    cleanup_model(session, PRODUCT, [("product_name", "like", f"{PREFIX}%")])


def _new_quotation(page, data, buyer):
    ref = call_kw(data["session"], "ir.model.data", "search_read",
                  args=[[("module", "=", "sales"), ("name", "=", "quotation_action")], ["res_id"]])
    page.goto(f"{BASE_URL}/web#action={ref[0]['res_id']}&model={ORDER}&view_type=list", timeout=TIMEOUT)
    page.locator("button.o_list_button_add:visible").first.click()
    box = page.locator(".o_form_view div[name='customer_id'] input").first
    box.wait_for(timeout=TIMEOUT)
    box.fill(f"{PREFIX} {buyer} {data['sfx']}")
    page.locator(".o-autocomplete--dropdown-item", has_text=f"{PREFIX} {buyer}").first.click()
    page.wait_for_timeout(2000)


def _offered_products(page):
    page.locator("div[name='order_line_ids'] .o_list_add_buttons button").click()
    page.locator("div[name='order_line_ids'] .o_selected_row div[name='product_id'] input").click()
    page.wait_for_timeout(2000)
    items = page.locator(".o-autocomplete--dropdown-item").all_inner_texts()
    return {m.group(1) for m in (re.match(rf"{PREFIX} (\w+) ", i.strip()) for i in items) if m}, items


def _line(page):
    row = page.locator("div[name='order_line_ids'] tr.o_data_row").last
    def number(name):
        cell = row.locator(f"td[name='{name}']")
        box = cell.locator("input")
        text = box.input_value() if box.count() else cell.inner_text()
        return float(text.replace(",", "") or 0)
    return number("unit_price"), number("discount")


def _pick(page, name):
    page.locator(".o-autocomplete--dropdown-item", has_text=f"{PREFIX} {name} ").first.click()
    page.wait_for_timeout(2000)


def _quantity(page, qty):
    page.locator("div[name='order_line_ids'] tr.o_data_row").last.locator("td[name='quantity']").click()
    box = page.locator("div[name='order_line_ids'] .o_selected_row div[name='quantity'] input")
    box.fill(str(qty))
    box.press("Tab")
    page.wait_for_timeout(2000)


def test_form_layout(logged_in_page, data):
    page = logged_in_page
    page.goto(f"{BASE_URL}/web#id={data['valid']}&model={CONDITION}&view_type=form", timeout=TIMEOUT)
    page.wait_for_selector(".o_form_view .o_notebook", timeout=TIMEOUT)
    tabs = [t.strip() for t in page.locator(".o_form_view .o_notebook_headers a").all_inner_texts()]
    assert tabs == ["Product", "Customer"]
    assert page.locator(".o_form_view div[name='date_start']").count() == 1
    assert page.locator(".o_notebook div[name='date_start']").count() == 0
    assert page.locator(".o_form_view .o_field_radio").count() == 0
    heads = [h for h in page.locator("div[name='product_ids'] thead th").all_inner_texts() if h.strip()]
    assert [h.strip() for h in heads] == ["Product", "Price", "Disc.%", "Min. Quantity"]
    page.locator(".o_notebook_headers a", has_text="Customer").click()
    assert page.locator("div[name='customer_ids'] tr.o_data_row").count() == 1


def test_grid_prefills_the_sales_price(logged_in_page, data):
    page = logged_in_page
    page.goto(f"{BASE_URL}/web#id={data['valid']}&model={CONDITION}&view_type=form", timeout=TIMEOUT)
    page.locator("button[name='action_edit']:visible").first.click()
    page.locator("div[name='product_ids'] .o_list_add_buttons button").click()
    page.locator("div[name='product_ids'] .o_selected_row div[name='product_id'] input").fill(f"{PREFIX} Unlisted")
    page.locator(".o-autocomplete--dropdown-item", has_text=f"{PREFIX} Unlisted").first.click()
    page.wait_for_timeout(1500)
    price = page.locator("div[name='product_ids'] .o_selected_row div[name='price'] input").input_value()
    assert price.replace(",", "") == "50000"


def test_order_only_offers_products_of_valid_conditions(logged_in_page, data):
    page = logged_in_page
    _new_quotation(page, data, "Buyer")
    offered, items = _offered_products(page)
    assert offered == {"Listed", "Tiered", "Open"}, items
    assert page.locator(".alert-warning:visible", has_text="no valid price condition").count() == 0


def test_customer_without_condition_sees_a_notice(logged_in_page, data):
    page = logged_in_page
    _new_quotation(page, data, "Nobody")
    assert page.locator(".alert-warning:visible", has_text="no valid price condition").count() == 1
    offered, items = _offered_products(page)
    assert offered == set(), items


def test_price_and_discount_come_from_the_grid(logged_in_page, data):
    page = logged_in_page
    _new_quotation(page, data, "Buyer")
    _offered_products(page)
    _pick(page, "Listed")
    assert _line(page) == (40000, 10)


def test_blank_price_uses_the_sales_price(logged_in_page, data):
    page = logged_in_page
    _new_quotation(page, data, "Buyer")
    _offered_products(page)
    _pick(page, "Open")
    assert _line(page) == (50000, 0)


def test_minimum_quantity_tiers(logged_in_page, data):
    page = logged_in_page
    _new_quotation(page, data, "Buyer")
    _offered_products(page)
    _pick(page, "Tiered")
    assert _line(page) == (50000, 0), "below the minimum: normal price"
    for qty, expected in ((5, (45000, 0)), (10, (30000, 20)), (7, (45000, 0)), (2, (50000, 0))):
        _quantity(page, qty)
        assert _line(page) == expected, qty


def test_customer_form_edits_the_same_list(data):
    session = data["session"]
    foreign = call_kw(session, CONDITION, "search", args=[[("price_name", "=", f"{PREFIX} foreign"),
                                                           ("price_condition_id", "like", data["sfx"])]])[0]
    call_kw(session, CUSTOMER, "write", args=[[data["Buyer"]], {"price_condition_ids": [(6, 0, [foreign])]}])
    read = lambda c: call_kw(session, CUSTOMER, "read", args=[[data[c]], ["price_condition_ids"]])[0]["price_condition_ids"]
    assert read("Buyer") == [foreign] and read("Other") == [foreign]
    call_kw(session, CUSTOMER, "write", args=[[data["Buyer"]], {"price_condition_ids": [(5,)]}])
    assert read("Buyer") == [] and read("Other") == [foreign]
