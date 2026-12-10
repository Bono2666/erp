"""The interface is English, except the Config > Master Data > Lainnya screens."""
import pytest

from .config import BASE_URL, TIMEOUT
from .helpers import api_session, call_kw

# model: (action, title, form labels)
INDONESIAN = {
    "general.country": ("country_action", "Negara", {"ID Negara", "Nama Negara"}),
    "general.state": ("state_action", "Provinsi", {"ID Provinsi", "Nama Provinsi", "Negara"}),
    "general.city": ("city_action", "Kota", {"ID Kota", "Nama Kota", "Provinsi"}),
    "general.district": ("district_action", "Kecamatan", {"ID Kecamatan", "Nama Kecamatan", "Kota"}),
    "general.village": ("village_action", "Desa/Kelurahan", {"ID Desa/Kelurahan", "Nama Desa/Kelurahan", "Kecamatan"}),
    "general.department": ("department_action", "Departemen", {"ID Departemen", "Nama Departemen", "Divisi"}),
    "general.location": ("location_action", "Lokasi", {"ID Lokasi", "Nama Lokasi"}),
    "general.division": ("division_action", "Divisi", {"ID Divisi", "Nama Divisi"}),
    "general.level_grade": ("level_grade_action", "Tingkat / Golongan", {"ID Tingkat / Golongan", "Nama Tingkat / Golongan"}),
}


def _action(session, module, name):
    return call_kw(session, "ir.model.data", "search_read",
                   args=[[("module", "=", module), ("name", "=", name)], ["res_id"]])[0]["res_id"]


def test_menus():
    session = api_session()
    rows = call_kw(session, "ir.ui.menu", "search_read", args=[[], ["complete_name"]])
    names = {r["complete_name"] for r in rows}
    assert {"Sales/Transaction/Quotation Order", "Sales/Transaction/Sales Order", "Sales/Master Data/Customer",
            "Sales/Setup/Price Condition", "HCM/Master Data/Employee", "HCM/Setup/Organization Structure",
            "Config/Master Data/User", "Config/Setup/Company"} <= names
    assert {f"Config/Master Data/Lainnya/{title}" for _name, title, _labels in INDONESIAN.values()} <= names


@pytest.mark.parametrize("model", INDONESIAN)
def test_lainnya_screens_are_indonesian(logged_in_page, model):
    page, session = logged_in_page, api_session()
    action, title, labels = INDONESIAN[model]
    page.goto(f"{BASE_URL}/web#action={_action(session, 'general', action)}&model={model}&view_type=list", timeout=TIMEOUT)
    page.wait_for_selector(".o_list_view", timeout=TIMEOUT)
    assert page.locator(".o_breadcrumb, .o_control_panel").first.inner_text().count(title)
    page.locator(".o_list_button_add:visible").first.click()
    page.wait_for_selector(".o_form_view .o_form_label:visible", timeout=TIMEOUT)
    text = page.locator(".o_form_view .o_form_label").all_inner_texts()
    assert labels <= {t.strip() for t in text}
    assert page.locator(".o_form_view div[name='model_description']").inner_text().strip() == title


@pytest.mark.parametrize("model,action,labels", [
    ("sales.customer", "sales.customer_action", {"Customer ID", "Customer Name"}),
    ("sales.price_condition", "sales.price_condition_action", {"Price Condition ID", "Price Name", "Validity"}),
    ("general.company", "general.company_action", {"Company ID", "Company Name"}),
])
def test_other_screens_are_english(logged_in_page, model, action, labels):
    page, session = logged_in_page, api_session()
    page.goto(f"{BASE_URL}/web#action={_action(session, *action.split('.'))}&model={model}&view_type=form", timeout=TIMEOUT)
    page.wait_for_selector(".o_form_view .o_form_label:visible", timeout=TIMEOUT)
    assert labels <= {t.strip() for t in page.locator(".o_form_view .o_form_label").all_inner_texts()}
