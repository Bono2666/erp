"""Customer Category screen: sub categories are maintained inside the category."""
import pytest

from .config import BASE_URL, TIMEOUT, unique_suffix
from .helpers import api_session, call_kw, cleanup_model

PREFIX = "E2E-CustCat"
CATEGORY, SUB_CATEGORY, CUSTOMER = "sales.cust_category", "sales.cust_sub_category", "sales.customer"


@pytest.fixture
def session():
    session = api_session()
    yield session
    cleanup_model(session, CUSTOMER, [("customer_name", "like", f"{PREFIX}%")])
    cleanup_model(session, SUB_CATEGORY, [("category_ref.category_name", "like", f"{PREFIX}%")])
    cleanup_model(session, CATEGORY, [("category_name", "like", f"{PREFIX}%")])


def _create(session, subs):
    name = f"{PREFIX}-{unique_suffix()}"
    cat_id = call_kw(session, CATEGORY, "create", args=[{
        "category_id": "E2E", "category_name": name,
        "sub_category_ids": [(0, 0, {"sub_category_name": s}) for s in subs],
    }])
    return cat_id, name


def _subs(session, cat_id):
    rows = call_kw(session, SUB_CATEGORY, "search_read",
                   args=[[("category_ref", "=", cat_id)], ["sub_category_name", "sub_category_id"]])
    return {r["sub_category_name"]: r["sub_category_id"] for r in rows}


def _open_list(page, session):
    ref = call_kw(session, "ir.model.data", "search_read",
                  args=[[("module", "=", "sales"), ("name", "=", "cust_category_action")], ["res_id"]])
    page.goto(f"{BASE_URL}/web#action={ref[0]['res_id']}&model={CATEGORY}&view_type=list", timeout=TIMEOUT)
    page.wait_for_selector(".o_list_view", timeout=TIMEOUT)


def _open(page, session, name, edit=False):
    _open_list(page, session)
    page.locator("tr.o_data_row", has_text=name).click()
    page.wait_for_selector(".o_form_view div[name='sub_category_ids']", timeout=TIMEOUT)
    if edit:
        page.locator("button[name='action_edit']").click()
        page.wait_for_selector(".o_form_view div[name='sub_category_ids'] .o_field_x2many_list_row_add a", timeout=TIMEOUT)


def _add_row(page, text):
    page.locator(".o_form_view div[name='sub_category_ids'] .o_field_x2many_list_row_add a").click()
    page.locator(".o_form_view div[name='sub_category_ids'] .o_selected_row div[name='sub_category_name'] input").fill(text)


def _rows(page):
    return page.locator(".o_form_view div[name='sub_category_ids'] tr.o_data_row")


def _save(page):
    page.locator("button[name='action_save']:visible").click()
    page.wait_for_timeout(3000)


def _cancel(page):
    page.locator(".o_form_view button:visible", has_text="Cancel").first.click()
    page.wait_for_timeout(3000)


def test_create_category_with_sub_categories(logged_in_page, session):
    page, name = logged_in_page, f"{PREFIX}-{unique_suffix()}"
    _open_list(page, session)
    page.locator("button.o_list_button_add:visible").first.click()
    page.wait_for_selector(".o_form_view div[name='sub_category_ids']", timeout=TIMEOUT)
    page.locator("div[name='category_id'] input").fill("E2E")
    page.locator("div[name='category_name'] textarea").fill(name)
    _add_row(page, "Sub A")
    _add_row(page, "Sub B")
    _save(page)
    cat_id = call_kw(session, CATEGORY, "search", args=[[("category_name", "=", name)]])[0]
    subs = _subs(session, cat_id)
    assert set(subs) == {"Sub A", "Sub B"}
    assert all(code.startswith("CUSTSUBCAT") for code in subs.values()), subs
    _open_list(page, session)
    assert "Sub A" in page.locator("tr.o_data_row", has_text=name).inner_text()


def test_sub_categories_read_only_until_edit(logged_in_page, session):
    _, name = _create(session, ["Sub A"])
    _open(logged_in_page, session, name)
    assert _rows(logged_in_page).count() == 1
    assert logged_in_page.locator(".o_field_x2many_list_row_add a").count() == 0
    assert logged_in_page.locator(".o_list_record_remove button").count() == 0


def test_edit_adds_renames_and_removes(logged_in_page, session):
    page = logged_in_page
    cat_id, name = _create(session, ["Keep", "Rename", "Remove"])
    _open(page, session, name, edit=True)
    _rows(page).filter(has_text="Remove").locator(".o_list_record_remove button").click()
    _rows(page).filter(has_text="Rename").locator("td[name='sub_category_name']").click()
    page.locator(".o_selected_row div[name='sub_category_name'] input").fill("Renamed")
    _add_row(page, "Added")
    _save(page)
    assert set(_subs(session, cat_id)) == {"Keep", "Renamed", "Added"}


def test_cancel_discards_everything(logged_in_page, session):
    page = logged_in_page
    cat_id, name = _create(session, ["Sub A", "Sub B"])
    _open(page, session, name, edit=True)
    page.locator("div[name='category_name'] textarea").fill(name + " CHANGED")
    _rows(page).filter(has_text="Sub A").locator(".o_list_record_remove button").click()
    _add_row(page, "Added")
    _cancel(page)
    assert set(_subs(session, cat_id)) == {"Sub A", "Sub B"}
    record = call_kw(session, CATEGORY, "read", args=[[cat_id], ["category_name", "is_edit"]])[0]
    assert (record["category_name"], record["is_edit"]) == (name, False)
    assert page.locator(".o_form_view, .o_list_view").count() and not page.locator(".o_error_dialog").count()


def test_cancel_new_category_saves_nothing(logged_in_page, session):
    page, name = logged_in_page, f"{PREFIX}-{unique_suffix()}"
    _open_list(page, session)
    page.locator("button.o_list_button_add:visible").first.click()
    page.wait_for_selector(".o_form_view div[name='sub_category_ids']", timeout=TIMEOUT)
    page.locator("div[name='category_name'] textarea").fill(name)
    _add_row(page, "Sub A")
    _cancel(page)
    assert call_kw(session, CATEGORY, "search", args=[[("category_name", "=", name)]]) == []
    page.wait_for_selector(".o_list_view", timeout=TIMEOUT)


def test_sub_category_in_use_cannot_be_removed(logged_in_page, session):
    page = logged_in_page
    cat_id, name = _create(session, ["In Use"])
    sub_id = call_kw(session, SUB_CATEGORY, "search", args=[[("category_ref", "=", cat_id)]])[0]
    template = call_kw(session, CUSTOMER, "search", args=[[]], kwargs={"limit": 1})
    if not template:
        pytest.skip("no customer to reassign")
    old = call_kw(session, CUSTOMER, "read", args=[template, ["cust_category", "cust_sub_category"]])[0]
    call_kw(session, CUSTOMER, "write", args=[template, {"cust_category": cat_id, "cust_sub_category": sub_id}])
    try:
        _open(page, session, name, edit=True)
        _rows(page).filter(has_text="In Use").locator(".o_list_record_remove button").click()
        _save(page)
        assert "cannot be deleted" in page.locator(".modal-dialog").inner_text()
        assert set(_subs(session, cat_id)) == {"In Use"}
    finally:
        call_kw(session, CUSTOMER, "write", args=[template, {
            f: old[f][0] if old[f] else False for f in ("cust_category", "cust_sub_category")}])
        call_kw(session, CATEGORY, "write", args=[[cat_id], {"is_edit": False}])
