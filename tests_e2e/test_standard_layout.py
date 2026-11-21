"""Standard screen layout from 'Menu Utama.xlsx':
module menus (Transaction, Master Data, Report, Setup, Help) and the
standard New / Exit buttons on master-data forms."""
from .config import BASE_URL, TIMEOUT
from .helpers import api_session, call_kw

STANDARD_SECTIONS = ["Transaction", "Master Data", "Report", "Setup", "Help"]


def _open_app(page, card_class):
    page.goto(f"{BASE_URL}/web", timeout=TIMEOUT)
    page.locator(f"button.home-menu-card.{card_class}").first.click()
    page.wait_for_selector(".o_menu_sections", timeout=TIMEOUT)
    page.wait_for_timeout(1500)


def _sections(page):
    return [t.strip() for t in page.locator(".o_menu_sections > *").all_inner_texts() if t.strip()]


def test_module_menu_order(logged_in_page):
    """Every module shows Transaction, Master Data, Report, Setup, Help in this order."""
    for card in ("home-card-hcm", "home-card-sales", "home-card-config"):
        _open_app(logged_in_page, card)
        assert _sections(logged_in_page) == STANDARD_SECTIONS, card


def _open_first_country(page):
    session = api_session()
    country_id = call_kw(session, "general.country", "search", args=[[]], kwargs={"limit": 1})[0]
    page.goto(f"{BASE_URL}/web#model=general.country&view_type=form&id={country_id}", timeout=TIMEOUT)
    page.wait_for_selector(".o_form_view", timeout=TIMEOUT)
    page.wait_for_timeout(1000)


def test_new_button_opens_empty_form(logged_in_page):
    """'New' on a saved record opens an empty form of the same model."""
    _open_first_country(logged_in_page)
    logged_in_page.locator("button[name='action_new']").click()
    logged_in_page.wait_for_timeout(2000)
    name_input = logged_in_page.locator("div[name='country_name'] textarea, div[name='country_name'] input").first
    assert name_input.input_value() == ""
    assert logged_in_page.locator("button[name='action_save']").is_visible()


def test_exit_button_returns_home(logged_in_page):
    """'Exit' leaves the screen and shows the Home module list."""
    _open_first_country(logged_in_page)
    logged_in_page.locator("button[name='action_exit']").click()
    logged_in_page.wait_for_selector("button.home-menu-card", timeout=TIMEOUT)
    assert logged_in_page.locator("button.home-menu-card").count() >= 1
