from selenium import webdriver
from selenium.webdriver.edge.options import Options

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1920,1080")

driver = webdriver.Edge(options=options)  # Selenium Manager fetches the driver
driver.get("https://www.microsoft.com")
print(driver.title)
driver.quit()
