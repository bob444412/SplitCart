from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time

def scrape_target(search_term):
    options = Options()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(options=options)

    url = f"https://www.target.com/s?searchTerm={search_term}"
    driver.get(url)

    time.sleep(5)

    products = []

    # Use stable data-test attribute
    items = driver.find_elements(By.CSS_SELECTOR, '[data-test="product-title"]')

    for item in items:
        name = item.text.strip()
        if name:
            products.append(name)

    driver.quit()

    return products


if __name__ == "__main__":
    results = scrape_target("tomato")

    print("\nFound product titles:\n")

    for r in results[:10]:
        print(r)