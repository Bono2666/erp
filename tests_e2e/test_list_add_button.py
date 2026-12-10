"""Detail grids have an 'Add' button above the grid instead of the 'Add a line' link."""
import pytest

from .config import BASE_URL, TIMEOUT
from .helpers import api_session, call_kw

GRIDS = [  # model, field, label, opens a dialog instead of an inline row
    ("sales.cust_category", "sub_category_ids", "Add Line", False),
    ("sales.products", "bom_ids", "Add Line", False),
    ("sales.price_condition", "product_ids", "Add Line", False),
    ("sales.sales_order", "order_line_ids", "Add Product", False),
    ("hcm.employee", "family_ids", "Add Line", False),
    ("hcm.employee", "education_ids", "Add Line", True),
    ("general.custom_users", "menu_ids", "Add Line", False),
]


@pytest.fixture
def session():
    return api_session()


def _show(page, field):
    """Return the grid, opening the notebook tab that holds it when needed."""
    grid = page.locator(f".o_form_view div[name='{field}']")
    tabs = page.locator(".o_form_view .o_notebook_headers a")
    for i in range(tabs.count()):
        if grid.count() and grid.first.is_visible():
            break
        tabs.nth(i).click()
        page.wait_for_timeout(500)
    if not grid.count() or not grid.first.is_visible():
        pytest.skip(f"{field} is not shown on this record")
    return grid.first


@pytest.mark.parametrize("model, field, label, dialog", GRIDS)
def test_add_button_above_grid(logged_in_page, session, model, field, label, dialog):
    page = logged_in_page
    ids = call_kw(session, model, "search", args=[[]], kwargs={"limit": 1})
    if not ids:
        pytest.skip(f"no {model} record")
    call_kw(session, model, "write", args=[ids, {"is_edit": False}])
    try:
        page.goto(f"{BASE_URL}/web#id={ids[0]}&model={model}&view_type=form", timeout=TIMEOUT)
        edit = page.locator(".o_form_view button[name='action_edit']:visible")
        edit.first.wait_for(timeout=TIMEOUT)
        page.wait_for_timeout(1000)
        assert page.locator(".o_list_add_buttons").count() == 0, "read-only grid must not offer Add"
        edit.first.click()
        page.locator(".o_form_view button:visible:has(span:text-is('Cancel'))").first.wait_for(timeout=TIMEOUT)
        page.wait_for_timeout(1000)

        grid = _show(page, field)
        assert grid.locator(".o_field_x2many_list_row_add").count() == 0
        button = grid.locator(".o_list_add_buttons button")
        assert button.count() == 1 and button.inner_text().strip() == label
        assert button.bounding_box()["y"] < grid.locator("table").first.bounding_box()["y"]

        rows = grid.locator("tr.o_data_row")
        before = rows.count()
        button.click()
        if dialog:
            page.wait_for_selector(".modal-dialog .o_form_view", timeout=TIMEOUT)
        else:
            grid.locator("tr.o_selected_row").wait_for(timeout=TIMEOUT)
            assert rows.count() == before + 1
    finally:
        call_kw(session, model, "write", args=[ids, {"is_edit": False}])
