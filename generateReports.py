import os, tempfile, time
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.common.exceptions import TimeoutException
from dotenv import load_dotenv

# ---- load .env ----
load_dotenv()
URL = os.environ.get("URL", "https://stb.deposco.com/home")
USERNAME = os.environ.get("USER_NAME")
PASSWORD = os.environ.get("PASS_WORD")

def writable_profile(prefix: str = "selenium-chrome-") -> Path:
    p = Path(tempfile.mkdtemp(prefix=prefix))
    (p / "downloads").mkdir(exist_ok=True)
    return p

def start_chrome():
    profile = writable_profile()
    dl = profile / "downloads"
    opts = ChromeOptions()
    opts.add_argument("--start-maximized")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument(f"--user-data-dir={profile}")
    opts.add_experimental_option("prefs", {
        "download.default_directory": str(dl),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    })
    driver = webdriver.Chrome(options=opts)
    driver._download_dir = dl
    return driver

# Simple heuristics (keep minimal)
USERNAME_CSS = [
    "input[type='email']","input[type='text']",
    "input[id*=user]","input[name*=user]",
    "input[id*=email]","input[name*=email]",
    "input[placeholder*=Email]","input[placeholder*=User]",
]
PASSWORD_CSS = [
    "input[type='password']","input[id*=pass]",
    "input[name*=pass]","input[placeholder*=Password]",
]

def find_first_visible(driver, selectors):
    for sel in selectors:
        try:
            for e in driver.find_elements(By.CSS_SELECTOR, sel):
                if e.is_displayed() and e.is_enabled():
                    return e
        except Exception:
            pass
    return None

def js_click(driver, el):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    driver.execute_script("arguments[0].click();", el)

# ---------- Export helpers ----------
def find_clickable_export(context):
    patterns = [
        "//*[self::button or self::a][@aria-label='Export' or @title='Export']",
        "//span[normalize-space()='Export']/ancestor::*[self::button or self::a][1]",
        "//*[self::button or self::a][normalize-space()='Export']",
        "//*[self::button or self::a][contains(translate(normalize-space(.),"
        "'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'export')]",
    ]
    for xp in patterns:
        try:
            return WebDriverWait(context, 4).until(EC.element_to_be_clickable((By.XPATH, xp)))
        except Exception:
            pass
    return None

def locate_export_button(driver):
    driver.switch_to.default_content()
    el = find_clickable_export(driver)
    if el: return el
    for fr in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.default_content()
            WebDriverWait(driver, 5).until(EC.frame_to_be_available_and_switch_to_it(fr))
            el = find_clickable_export(driver)
            if el: return el
        except Exception:
            continue
    driver.switch_to.default_content()
    return None

def get_active_dialog(driver):
    driver.switch_to.default_content()
    panes = [p for p in driver.find_elements(By.CSS_SELECTOR, ".cdk-overlay-container .cdk-overlay-pane") if p.is_displayed()]
    if panes:
        container = panes[-1]
        try:
            return container.find_element(By.CSS_SELECTOR, ".mat-dialog-container, [role='dialog']")
        except Exception:
            return container
    try:
        return driver.find_element(By.XPATH, "//*[contains(@class,'dialog') or @role='dialog'][not(@aria-hidden='true')]")
    except Exception:
        return None
# ------------------------------------

if __name__ == "__main__":
    driver = start_chrome()
    try:
        driver.get(URL)
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        time.sleep(0.5)

        # Login if fields + creds are present
        user_el = find_first_visible(driver, USERNAME_CSS)
        pass_el = find_first_visible(driver, PASSWORD_CSS)
        if user_el and pass_el and USERNAME and PASSWORD:
            user_el.clear(); user_el.send_keys(USERNAME)
            pass_el.clear(); pass_el.send_keys(PASSWORD); pass_el.send_keys(Keys.RETURN)
            print("Submitted login form.")
            try:
                WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            except Exception:
                pass

        # ========= Performance → Reports and Metrics =========
        perf_li = WebDriverWait(driver, 12).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "li.menu-item[title='Performance']"))
        )
        if "open" not in (perf_li.get_attribute("class") or ""):
            try:
                js_click(driver, perf_li.find_element(By.CSS_SELECTOR, ".toggle-icon"))
            except Exception:
                try:
                    js_click(driver, perf_li.find_element(By.CSS_SELECTOR, "a.menu-item-link"))
                except Exception:
                    pass
            WebDriverWait(driver, 5).until(lambda d: "open" in (perf_li.get_attribute("class") or ""))

        reports_link = WebDriverWait(driver, 12).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR,
                "li.menu-item[title='Performance'] li.submenu[title='Reports and Metrics'] a.submenu-item"))
        )
        js_click(driver, reports_link)

        # ========= Company Reports tab =========
        company_tab = WebDriverWait(driver, 12).until(
            EC.element_to_be_clickable((By.XPATH,
                "//div[@role='tab'][.//span[contains(@class,'mdc-tab__text-label')][normalize-space()='Company Reports']]"))
        )
        js_click(driver, company_tab)

        try:
            pid = company_tab.get_attribute("aria-controls")
            if pid:
                WebDriverWait(driver, 12).until(EC.visibility_of_element_located((By.ID, pid)))
        except Exception:
            pass

        # ========= Northam Item View =========
        northam = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.XPATH, "//a[normalize-space()='Northam Item View']"))
        )
        js_click(driver, northam)

        # Wait for the report table/header
        WebDriverWait(driver, 20).until(
            EC.any_of(
                EC.presence_of_element_located((By.XPATH, "//*[contains(normalize-space(),'Report Results')]")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "table, .grid, .ag-center-cols-container"))
            )
        )

        # ========= Export button =========
        export_btn = locate_export_button(driver)
        if not export_btn:
            raise RuntimeError("Export button not found.")
        js_click(driver, export_btn)

        # ========= Export modal handling =========
        dialog = WebDriverWait(driver, 12).until(lambda d: get_active_dialog(d))
        if not dialog:
            raise RuntimeError("Export dialog did not appear.")

        # File Name -> NorthamReport-ItemView-<YYYY-MM-DD>
        fname = f"NorthamReport-ItemView-{datetime.now().strftime('%Y-%m-%d')}"

        # File name input
        try:
            name_input = dialog.find_element(By.XPATH, ".//label[normalize-space()='File Name']/following::input[1]")
        except Exception:
            name_input = dialog.find_element(By.XPATH, ".//input[not(@type='hidden')][1]")
        name_input.clear(); name_input.send_keys(fname)

        # Select PDF radio
        try:
            pdf_click_target = dialog.find_element(By.XPATH, ".//*[normalize-space()='PDF']/ancestor::*[self::label or self::div or self::span][1]")
        except Exception:
            pdf_click_target = dialog.find_element(By.XPATH, ".//*[normalize-space()='PDF']/preceding::input[@type='radio'][1] | .//*[normalize-space()='PDF']/following::input[@type='radio'][1]")
        js_click(driver, pdf_click_target)

        # Ensure "All" rows selected
        try:
            all_click_target = dialog.find_element(By.XPATH, ".//*[normalize-space()='All']/ancestor::*[self::label or self::div or self::span][1]")
            js_click(driver, all_click_target)
        except Exception:
            pass

        # Click Export (enabled)
        export_confirm = WebDriverWait(dialog, 10).until(
            EC.element_to_be_clickable((
                By.XPATH,
                ".//button[not(@disabled) and (normalize-space()='Export' or .//span[normalize-space()='Export'] or contains(translate(normalize-space(.),'EXPORT','export'),'export'))]"
            ))
        )
        js_click(driver, export_confirm)
        print(f"Export started: {fname}.pdf (All rows).")

        # (Optional) small delay to observe
        time.sleep(2)
        print("\nPress Enter to quit.")
        input()

    finally:
        driver.quit()
        print("[chrome] Quit.")
