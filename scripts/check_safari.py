"""Safari smoke test for the static front end on an isolated macOS runner."""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

with webdriver.Safari() as driver:
    driver.set_window_size(1200, 800)
    driver.get("http://127.0.0.1:8090/")
    wait = WebDriverWait(driver, 15)
    wait.until(lambda browser: browser.find_element(By.CSS_SELECTOR, "main h1").is_displayed())
    print("Safari", driver.capabilities["browserVersion"], driver.title)
    assert driver.execute_script("return document.documentElement.scrollWidth <= innerWidth + 1")
    driver.find_element(By.CSS_SELECTOR, ".language-switch button:last-child").click()
    wait.until(lambda browser: browser.find_element(By.TAG_NAME, "html").get_attribute("lang") == "en")
    driver.find_element(By.CSS_SELECTOR, ".header-access").click()
    wait.until(lambda browser: browser.find_element(By.ID, "login-email").is_displayed())
    assert driver.find_element(By.ID, "login-password").is_displayed()
    print("OK: inicio, ancho, idioma y acceso")
