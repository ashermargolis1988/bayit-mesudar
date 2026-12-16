from uuid import uuid4

import pytest

pytest.importorskip("pytest_playwright")
expect = pytest.importorskip("playwright.sync_api").expect
pytestmark = pytest.mark.e2e


def test_shared_workspace(page, new_context, credentials, site_url):
    run_id = uuid4().hex
    alice_name = f"אור {run_id[:8]}"
    bob_name = f"גל {run_id[:8]}"
    alice = {**credentials(f"alice-{run_id}@example.com"), "password": "stonewax"}
    bob = credentials(f"bob-{run_id}@example.com")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    bob_page = new_context().new_page()
    bob_page.on("pageerror", lambda error: errors.append(str(error)))

    # Bob's registration is setup. Alice's registration and Bob's login use the UI.
    response = bob_page.request.post(f"{site_url}/api/auth/register", data={**bob, "name": bob_name})
    assert response.status == 201
    assert bob_page.request.post(f"{site_url}/api/auth/logout").status == 204

    page.goto(site_url)
    expect(page.get_by_role("heading", name="התחברות")).to_be_visible()
    expect(page.get_by_role("heading", name="משימות משותפות")).to_be_hidden()
    assert page.request.get(f"{site_url}/api/tasks").status == 401
    assert page.request.get(f"{site_url}/api/users").status == 401
    page.get_by_role("button", name="מעבר להרשמה").click()
    page.get_by_label("שם", exact=True).fill(alice_name)
    page.get_by_label("דוא״ל").fill(alice["email"])
    password = page.get_by_label("סיסמה", exact=True)
    expect(password).to_have_attribute("minlength", "8")
    password.fill(alice["password"])
    page.get_by_label("אימות סיסמה").fill(alice["password"])
    page.get_by_role("button", name="הרשמה", exact=True).click()
    expect(page.locator("#account-name")).to_have_text(alice_name)

    first_title = f"משימה חדשה {run_id}"
    second_title = f"משימה לעריכה {run_id}"
    assignee = page.get_by_label("אחראי/ת")
    expect(assignee).to_be_enabled()
    page.get_by_label("כותרת").fill(first_title)
    page.get_by_role("button", name="הוספת משימה").click()
    first = page.get_by_role("article").filter(has_text=first_title)
    expect(first.get_by_text("ללא אחראי · חד-פעמית")).to_be_visible()
    expect(page.get_by_label("כותרת")).to_have_value("")
    first.get_by_role("button", name="עריכה").click()
    assignee.select_option(label=bob_name)
    page.get_by_role("button", name="שמירת שינויים").click()
    expect(first.get_by_text(bob_name, exact=False)).to_be_visible()
    expect(page.get_by_role("heading", name="משימה חדשה", exact=True)).to_be_visible()

    page.get_by_label("כותרת").fill(second_title)
    assignee.select_option(label=bob_name)
    page.get_by_role("button", name="הוספת משימה").click()
    expect(page.get_by_role("article").filter(has_text=second_title)).to_contain_text(bob_name)
    page.set_viewport_size({"width": 360, "height": 740})
    expect(page.get_by_role("heading", name="משימות משותפות")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    bob_page.goto(site_url)
    bob_page.get_by_label("דוא״ל").fill(bob["email"])
    bob_page.get_by_label("סיסמה", exact=True).fill(bob["password"])
    bob_page.get_by_role("button", name="התחברות", exact=True).click()
    expect(bob_page.locator("#account-name")).to_have_text(bob_name)
    bob_page.reload()
    expect(bob_page.get_by_role("article").filter(has_text=first_title)).to_contain_text(bob_name)
    second = bob_page.get_by_role("article").filter(has_text=second_title)
    expect(second).to_contain_text(bob_name)

    edited_title = f"משימה מעודכנת {run_id}"
    second.get_by_role("button", name="עריכה").click()
    bob_page.get_by_label("כותרת").fill(edited_title)
    bob_page.get_by_label("אחראי/ת").select_option(label=alice_name)
    bob_page.get_by_role("button", name="שמירת שינויים").click()
    edited = bob_page.get_by_role("article").filter(has_text=edited_title)
    expect(edited).to_contain_text(alice_name)
    expect(bob_page.get_by_role("heading", name="משימה חדשה", exact=True)).to_be_visible()
    edited.get_by_role("button", name="עריכה").click()
    bob_page.get_by_label("אחראי/ת").select_option(label="ללא אחראי")
    bob_page.get_by_role("button", name="שמירת שינויים").click()
    expect(edited).to_contain_text("ללא אחראי")
    toggle = edited.get_by_role("button", name="שינוי סטטוס")
    toggle.click()
    expect(toggle).to_have_text("✓")
    page.reload()
    expect(page.get_by_role("article").filter(has_text=edited_title)).to_contain_text("✓")
    edited.get_by_role("button", name="מחיקה").click()
    expect(edited).to_have_count(0)
    bob_page.get_by_role("article").filter(has_text=first_title).get_by_role(
        "button", name="מחיקה"
    ).click()
    expect(bob_page.get_by_role("article").filter(has_text=first_title)).to_have_count(0)

    bob_page.get_by_role("button", name="התנתקות").click()
    expect(bob_page.get_by_role("heading", name="התחברות")).to_be_visible()
    expect(bob_page.get_by_role("heading", name="משימות משותפות")).to_be_hidden()
    assert bob_page.request.get(f"{site_url}/api/tasks").status == 401
    assert page.request.get(f"{site_url}/api/tasks").status == 200
    assert errors == []


@pytest.mark.browser_context_args(viewport={"width": 360, "height": 740})
def test_guest_can_use_login_with_keyboard_on_mobile(page, site_url):
    page.goto(site_url)
    expect(page.locator("html")).to_have_attribute("lang", "he")
    expect(page.locator("html")).to_have_attribute("dir", "rtl")
    expect(page.get_by_role("heading", name="התחברות")).to_be_visible()
    expect(page.get_by_label("דוא״ל")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.get_by_label("סיסמה", exact=True)).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="התחברות", exact=True)).to_be_focused()
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", name="הרשמה")).to_be_visible()
    expect(page.get_by_label("שם", exact=True)).to_be_focused()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

def test_registration_rejects_mismatched_passwords(page, site_url):
    page.goto(site_url)
    page.get_by_role("button", name="מעבר להרשמה").click()
    page.get_by_label("שם", exact=True).fill("Learner")
    page.get_by_label("דוא״ל", exact=True).fill("learner@example.com")
    page.locator("#auth-password").fill("12345678")
    page.locator("#auth-confirm").fill("12345679")
    page.get_by_role("button", name="הרשמה", exact=True).click()
    expect(page.get_by_text("הסיסמאות אינן תואמות.", exact=True)).to_be_visible()
    expect(page.locator("#auth-confirm")).to_be_focused()
    