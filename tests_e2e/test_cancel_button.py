"""'Cancel' must throw away unsaved changes on every form with the standard header."""
import pytest

from .config import BASE_URL, TIMEOUT
from .helpers import api_session, call_kw

MODELS = [
    "general.country", "general.state", "general.city", "general.district", "general.village",
    "general.department", "general.company", "general.location", "general.division", "general.level_grade",
    "general.custom_users", "hcm.position", "hcm.employee",
    "sales.payment_terms", "sales.terms_and_conditions", "sales.cust_category", "sales.cust_type",
    "sales.cust_area", "sales.products", "sales.product_type", "sales.product_unit", "sales.product_category",
    "sales.price_condition", "sales.customer", "sales.taxes", "sales.sales_order", "sales.sales_approval_matrix",
]
CANCEL = ".o_form_view button:visible:has(span:text-is('Cancel'))"
MARKER = "E2E SHOULD NOT BE SAVED"
# First plain text box of the form (not a many2one, date or number)
EDITABLE = ", ".join(
    f".o_form_view .{cls}:not(.o_readonly_modifier) {tag}:visible"
    for cls in ("o_field_char", "o_field_text", "o_field_email", "o_field_phone", "o_field_url")
    for tag in ("input", "textarea"))


@pytest.fixture
def session():
    return api_session()


def _snapshot(session, model, rec_id):
    defs = call_kw(session, model, "fields_get", args=[[], ["type", "store"]])
    names = [n for n, d in defs.items()
             if d.get("store") and d["type"] != "binary" and n not in ("is_edit", "write_date", "write_uid")]
    return call_kw(session, model, "read", args=[[rec_id], names])[0]


def _open_in_edit_mode(page, session, model):
    ids = call_kw(session, model, "search", args=[[]], kwargs={"limit": 1})
    if not ids:
        pytest.skip(f"no {model} record")
    call_kw(session, model, "write", args=[ids, {"is_edit": False}])
    page.goto(f"{BASE_URL}/web#id={ids[0]}&model={model}&view_type=form", timeout=TIMEOUT)
    edit = page.locator(".o_form_view button[name='action_edit']:visible")
    page.wait_for_selector(".o_form_view header, .o_form_view .o_form_statusbar", timeout=TIMEOUT)
    page.wait_for_timeout(1500)
    if not edit.count():
        pytest.skip(f"{model} {ids[0]} is not editable in its current state")
    edit.first.click()
    page.locator(CANCEL).first.wait_for(timeout=TIMEOUT)
    page.wait_for_timeout(1500)
    return ids[0]


def _type_something(page):
    box = page.locator(EDITABLE).first
    if not box.count():
        pytest.skip("no plain text field on this form")
    box.fill(MARKER)


@pytest.mark.parametrize("reload_page", [False, True], ids=["", "after-F5"])
@pytest.mark.parametrize("model", MODELS)
def test_cancel_discards_changes(logged_in_page, session, model, reload_page):
    page = logged_in_page
    rec_id = _open_in_edit_mode(page, session, model)
    before = _snapshot(session, model, rec_id)
    try:
        if reload_page:
            page.reload()
            page.locator(CANCEL).first.wait_for(timeout=TIMEOUT)
            page.wait_for_timeout(1500)
        _type_something(page)
        page.locator(CANCEL).first.click()
        page.wait_for_timeout(3000)
        after = _snapshot(session, model, rec_id)
        assert after == before, {k: (before[k], after[k]) for k in before if before[k] != after[k]}
        assert not call_kw(session, model, "read", args=[[rec_id], ["is_edit"]])[0]["is_edit"]
        assert not page.locator(".o_error_dialog").count()
    finally:
        now = _snapshot(session, model, rec_id)
        changed = {k: before[k] for k in before if now[k] == MARKER}
        call_kw(session, model, "write", args=[[rec_id], {**changed, "is_edit": False}])


@pytest.mark.parametrize("module, action, model, field", [
    ("general", "country_action", "general.country", "country_name"),
    ("hcm", "position_action", "hcm.position", "name"),
    ("sales", "cust_type_action", "sales.cust_type", "type_name"),
    ("sales", "customer_action", "sales.customer", "customer_name"),
])
def test_cancel_new_record_saves_nothing(logged_in_page, session, module, action, model, field):
    """Cancel on a new record creates nothing and goes back to the list."""
    page = logged_in_page
    ref = call_kw(session, "ir.model.data", "search_read",
                  args=[[("module", "=", module), ("name", "=", action)], ["res_id"]])
    count = call_kw(session, model, "search_count", args=[[]])
    page.goto(f"{BASE_URL}/web#action={ref[0]['res_id']}&model={model}&view_type=list", timeout=TIMEOUT)
    page.wait_for_selector(".o_list_view", timeout=TIMEOUT)
    page.locator("button.o_list_button_add:visible").first.click()
    box = page.locator(f".o_form_view div[name='{field}'] textarea, .o_form_view div[name='{field}'] input").first
    box.wait_for(timeout=TIMEOUT)
    box.fill(MARKER)
    page.locator(CANCEL).first.click()
    page.wait_for_selector(".o_list_view", timeout=TIMEOUT)
    assert call_kw(session, model, "search_count", args=[[]]) == count
    assert not page.locator(".o_error_dialog").count()
