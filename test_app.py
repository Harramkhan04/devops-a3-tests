import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE = os.getenv("BASE_URL", "http://localhost:8081")


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"):
        options.add_argument(arg)
    path = "/usr/bin/chromedriver"
    service = Service(path) if os.path.exists(path) else Service()
    d = webdriver.Chrome(options=options, service=service)
    d.implicitly_wait(5)
    d.get(BASE)
    yield d
    d.quit()


def new_user():
    tag = uuid.uuid4().hex[:8]
    return f"User {tag}", f"{tag}@test.com"


def click(d, element):
    """Click and wait for the next page to load."""
    old = d.find_element(By.TAG_NAME, "html")
    element.click()
    WebDriverWait(d, 10).until(EC.staleness_of(old))


def text(d, element_id):
    return d.find_element(By.ID, element_id).text


def fill(d, field, value):
    box = d.find_element(By.NAME, field)
    box.clear()
    box.send_keys(value)


def save(d, name, email):
    fill(d, "name", name)
    fill(d, "email", email)
    click(d, d.find_element(By.ID, "save"))


def search(d, term):
    fill(d, "q", term)
    click(d, d.find_element(By.ID, "search"))


def rows(d):
    d.implicitly_wait(0)
    found = [r.text for r in d.find_elements(By.CSS_SELECTOR, "tr.user")]
    d.implicitly_wait(5)
    return found


def add(d):
    name, email = new_user()
    save(d, name, email)
    return name, email


def open_edit(d, email):
    search(d, email)
    click(d, d.find_element(By.LINK_TEXT, "Edit"))


def test_01_page_title(driver):
    assert driver.title == "User Manager"


def test_02_heading(driver):
    assert driver.find_element(By.TAG_NAME, "h1").text == "User Manager"


def test_03_form_fields_present(driver):
    for field in ("name", "email", "q"):
        assert driver.find_element(By.NAME, field).is_displayed()


def test_04_seed_user_loaded_from_database(driver):
    search(driver, "fa23-bds-014@student.com")
    assert len(rows(driver)) == 1


def test_05_add_user_shows_message(driver):
    add(driver)
    assert text(driver, "msg") == "User added"


def test_06_added_user_persists_after_reload(driver):
    _, email = add(driver)
    driver.get(BASE)
    assert any(email in r for r in rows(driver))


def test_07_empty_name_rejected(driver):
    _, email = new_user()
    save(driver, "", email)
    assert text(driver, "error") == "Name is required"


def test_08_invalid_email_rejected(driver):
    save(driver, "Bad Email", "not-an-email")
    assert text(driver, "error") == "Enter a valid email"


def test_09_duplicate_email_rejected(driver):
    save(driver, "Copy", "fa23-bds-014@student.com")
    assert text(driver, "error") == "Email already exists"


def test_10_search_by_name(driver):
    name, _ = add(driver)
    search(driver, name)
    assert len(rows(driver)) == 1


def test_11_search_with_no_match(driver):
    search(driver, uuid.uuid4().hex)
    assert rows(driver) == []
    assert text(driver, "count") == "0"


def test_12_edit_form_is_prefilled(driver):
    name, email = add(driver)
    open_edit(driver, email)
    assert driver.find_element(By.NAME, "name").get_attribute("value") == name
    assert text(driver, "save") == "Update"


def test_13_update_user(driver):
    _, email = add(driver)
    open_edit(driver, email)
    save(driver, "Updated Name", email)
    assert text(driver, "msg") == "User updated"
    search(driver, email)
    assert "Updated Name" in rows(driver)[0]


def test_14_delete_user(driver):
    _, email = add(driver)
    search(driver, email)
    click(driver, driver.find_element(By.NAME, "delete"))
    assert text(driver, "msg") == "User deleted"
    search(driver, email)
    assert rows(driver) == []


def test_15_count_increases_after_add(driver):
    before = int(text(driver, "count"))
    add(driver)
    assert int(text(driver, "count")) == before + 1


def test_16_html_input_is_escaped(driver):
    _, email = new_user()
    save(driver, "<b>bold</b>", email)
    search(driver, email)
    assert "<b>bold</b>" in rows(driver)[0]
