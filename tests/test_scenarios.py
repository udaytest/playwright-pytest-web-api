import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

BASE_URL = os.getenv("BASE_URL", "https://testautomationpractice.blogspot.com/")


@pytest.fixture(autouse=True)
def open_practice_page(page: Page) -> None:
    page.goto(BASE_URL, wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Automation Testing Practice").first).to_be_visible()


@pytest.mark.case("TC-01", "REQ-01", "Enter profile data and select form options")
def test_data_entry_form_retains_values(page: Page) -> None:
    page.locator("#name").fill("Taylor Tester")
    page.locator("#email").fill("taylor@example.com")
    page.locator("#phone").fill("5551234567")
    page.locator("#textarea").fill("42 Test Street")

    gender = page.locator("#male")
    monday = page.locator("#monday")
    gender.check()
    monday.check()

    country = page.locator("#country")
    if country.locator("option[value='canada']").count():
        country.select_option("canada")
        expect(country).to_have_value("canada")
    colors = page.locator("#colors")
    if colors.locator("option[value='blue']").count():
        colors.select_option("blue")
        expect(colors).to_have_value("blue")

    expect(page.locator("#name")).to_have_value("Taylor Tester")
    expect(page.locator("#email")).to_have_value("taylor@example.com")
    expect(page.locator("#phone")).to_have_value("5551234567")
    expect(page.locator("#textarea")).to_have_value("42 Test Street")
    expect(gender).to_be_checked()
    expect(monday).to_be_checked()


@pytest.mark.case("TC-02", "REQ-02", "Upload one file using the single-file control")
def test_single_file_upload(page: Page, tmp_path: Path) -> None:
    upload = tmp_path / "single-upload.txt"
    upload.write_text("single upload sample", encoding="utf-8")
    single_upload = page.locator("#singleFileInput")
    expect(single_upload).to_be_attached()
    single_upload.set_input_files(str(upload))
    expect(single_upload).to_have_value(re.compile(r"single-upload\.txt$"))


@pytest.mark.case("TC-03", "REQ-02", "Upload multiple files using the multi-file control")
def test_multiple_file_upload(page: Page, tmp_path: Path) -> None:
    first = tmp_path / "first-upload.txt"
    second = tmp_path / "second-upload.txt"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")

    multiple_upload = page.locator("#multipleFilesInput")
    expect(multiple_upload).to_be_attached()
    multiple_upload.set_input_files([str(first), str(second)])
    selected_names = multiple_upload.evaluate(
        "element => Array.from(element.files, file => file.name)"
    )
    assert selected_names == ["first-upload.txt", "second-upload.txt"]


@pytest.mark.case("TC-04", "REQ-03", "Verify headings and records in the static book table")
def test_static_book_table_has_expected_rows(page: Page) -> None:
    table = page.get_by_role("table").filter(has_text="Learn Selenium").first
    expect(table).to_be_visible()
    expect(table).to_contain_text("BookName")
    expect(table).to_contain_text("Author")
    expect(table).to_contain_text("Learn Selenium")
    expect(table).to_contain_text("Amit")


@pytest.mark.case("TC-05", "REQ-04", "Verify dynamic process metrics are displayed")
def test_dynamic_table_exposes_process_metrics(page: Page) -> None:
    for metric in ("CPU load of Chrome process", "Memory Size of Firefox process", "Network speed of Chrome process", "Disk space of Firefox process"):
        expect(page.get_by_text(re.compile(re.escape(metric)), exact=False).first).to_be_visible()


@pytest.mark.case("TC-06", "REQ-05", "Verify pagination changes the displayed products")
def test_pagination_changes_product_rows(page: Page) -> None:
    smartphone_row = page.get_by_role("row").filter(has_text="Smartphone").first
    expect(smartphone_row).to_be_visible()
    page.locator("#pagination").get_by_role("link", name="2", exact=True).click()
    expect(page.get_by_role("row").filter(has_text="Smartphone")).to_have_count(0)
    expect(page.get_by_role("row").filter(has_text="Bluetooth Speaker")).to_be_visible()


@pytest.mark.case("TC-07", "REQ-06", "Verify the dynamic button enters its running state")
def test_dynamic_button_starts(page: Page) -> None:
    start_button = page.get_by_role("button", name="START", exact=True)
    expect(start_button).to_be_visible()
    start_button.click()
    expect(page.locator('button[name="stop"]')).to_have_text("STOP")


@pytest.mark.case("TC-08", "REQ-07", "Open and accept the simple browser alert")
def test_simple_alert_is_opened_and_accepted(page: Page) -> None:
    dialogs = []

    def accept_dialog(dialog) -> None:
        dialogs.append(dialog.type)
        dialog.accept()

    page.once("dialog", accept_dialog)
    page.get_by_role("button", name=re.compile("Simple Alert", re.I)).click()
    assert dialogs == ["alert"]


@pytest.mark.case("TC-09", "REQ-07", "Accept and dismiss the confirmation dialog")
def test_confirmation_alert_can_be_accepted_and_dismissed(page: Page) -> None:
    button = page.get_by_role("button", name=re.compile("Confirmation Alert", re.I))
    dialog_types = []

    def accept_dialog(dialog) -> None:
        dialog_types.append(dialog.type)
        dialog.accept()

    page.once("dialog", accept_dialog)
    button.click()
    assert dialog_types == ["confirm"]

    def dismiss_dialog(dialog) -> None:
        dialog_types.append(dialog.type)
        dialog.dismiss()

    page.once("dialog", dismiss_dialog)
    button.click()
    assert dialog_types == ["confirm", "confirm"]


@pytest.mark.case("TC-10", "REQ-07", "Submit text through the prompt dialog")
def test_prompt_alert_accepts_text(page: Page) -> None:
    dialogs = []

    def accept_prompt(dialog) -> None:
        dialogs.append((dialog.type, dialog.default_value))
        dialog.accept("Playwright test input")

    page.once("dialog", accept_prompt)
    page.get_by_role("button", name=re.compile("Prompt Alert", re.I)).click()
    assert dialogs and dialogs[0][0] == "prompt"


@pytest.mark.case("TC-11", "REQ-08", "Verify hovering reveals menu options")
def test_hover_reveals_menu_options(page: Page) -> None:
    menu_button = page.get_by_role("button", name="Point Me", exact=True)
    menu_button.hover()
    menu = menu_button.locator("..").locator(".dropdown-content")
    expect(menu.get_by_text("Mobiles", exact=True)).to_be_visible()
    expect(menu.get_by_text("Laptops", exact=True)).to_be_visible()


@pytest.mark.case("TC-12", "REQ-09", "Verify double-click copies source text")
def test_double_click_copies_text(page: Page) -> None:
    page.get_by_role("button", name="Copy Text", exact=True).dblclick()
    destination = page.locator("#field2")
    expect(destination).to_have_value("Hello World!")


@pytest.mark.case("TC-13", "REQ-10", "Drop the draggable item and verify target feedback")
def test_drag_and_drop_places_item_in_target(page: Page) -> None:
    draggable = page.locator("#draggable")
    drop_target = page.locator("#droppable")
    expect(draggable).to_be_visible()
    draggable.drag_to(drop_target)
    expect(drop_target).to_have_text("Dropped!")


@pytest.mark.case("TC-14", "REQ-11", "Verify the price slider responds to keyboard input")
def test_price_slider_is_keyboard_operable(page: Page) -> None:
    slider = page.locator("#slider-range .ui-slider-handle").first
    expect(slider).to_be_visible()
    old_value = page.locator("#amount").input_value()
    slider.focus()
    slider.press("ArrowRight")
    new_value = page.locator("#amount").input_value()
    assert old_value != new_value


@pytest.mark.case("TC-15", "REQ-12", "Select an item from the scrolling dropdown")
def test_scrolling_dropdown_has_selectable_options(page: Page) -> None:
    heading = page.get_by_role("heading", name=re.compile("Scrolling DropDown", re.I))
    expect(heading).to_be_visible()
    dropdown = page.get_by_placeholder("Select an item")
    dropdown.fill("Item 1")
    option = page.get_by_text("Item 1", exact=True).last
    expect(option).to_be_visible()
    option.click()
    expect(dropdown).to_have_value("Item 1")


@pytest.mark.case("TC-16", "REQ-13", "Verify product links and broken-link examples")
def test_product_and_broken_link_examples_are_present(page: Page) -> None:
    expect(page.get_by_role("link", name="Apple", exact=True)).to_have_attribute("href", re.compile("apple\\.com"))
    for error_code in ("400", "401", "403", "404", "408", "500", "502", "503"):
        expect(page.get_by_role("link", name=f"Errorcode {error_code}", exact=True)).to_be_attached()


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
