from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import time


def search_wholefoods_multiple(items):

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    results = {}

    try:
        for item in items:

            # Amazon Fresh search page (Whole Foods products appear here)
            search_url = f"https://www.amazon.com/s?k={item}&i=amazonfresh"
            driver.get(search_url)

            time.sleep(4)

            # Try finding price elements
            prices = driver.find_elements(By.CSS_SELECTOR, "span.a-price-whole")

            if prices:
                whole = prices[0].text
                fraction_elements = driver.find_elements(By.CSS_SELECTOR, "span.a-price-fraction")

                if fraction_elements:
                    fraction = fraction_elements[0].text
                    price_value = float(f"{whole}.{fraction}")
                else:
                    price_value = float(whole)

                results[item] = price_value
                print(f"{item} → {price_value}")

            else:
                results[item] = None
                print(f"{item} → Not found")

    except Exception as e:
        print("Whole Foods scraper error:", e)

    finally:
        driver.quit()

    return results


# Test block
if __name__ == "__main__":
    items = ["milk", "bread"]
    output = search_wholefoods_multiple(items)
    print("Returned:", output)