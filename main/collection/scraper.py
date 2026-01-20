from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
import time
import csv
from pathlib import Path


def scrape_recommendations(seed_url, max_steps=50):
    BASE_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = BASE_DIR / "output"
    OUTPUT_DIR.mkdir(exist_ok=True)

    OUTPUT_FILE = OUTPUT_DIR / "recommendation_walk.csv"

    options = Options()
    options.add_argument("--mute-audio")
    options.add_argument("--disable-notifications")
    options.add_argument("--start-maximized")
    
    # 🚀 PERFORMANCE OPTIMIZATIONS
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-images")  # Don't load images
    options.add_argument("--blink-settings=imagesEnabled=false")
    
    # Disable unnecessary features
    prefs = {
        "profile.managed_default_content_settings.images": 2,  # Disable images
        "profile.default_content_setting_values.notifications": 2,
        "profile.managed_default_content_settings.stylesheets": 2,  # Disable CSS (optional)
    }
    options.add_experimental_option("prefs", prefs)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # Reduced wait time from 30 to 10 seconds
    wait = WebDriverWait(driver, 10)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["step", "title", "url"])

    driver.get(seed_url)
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "ytd-app")))
    time.sleep(2)  # Reduced from 4 to 2 seconds

    current_url = seed_url

    for step in range(max_steps):
        print(f"\n--- STEP {step} ---")

        # Reduced scroll iterations and delay
        for _ in range(1):  # Reduced from 2 to 1
            driver.execute_script("window.scrollBy(0, 800);")
            time.sleep(0.5)  # Reduced from 1 to 0.5 seconds

        # 🔴 FALLBACK-BASED EXTRACTION (ROBUST)
        all_links = driver.find_elements(By.XPATH, "//a[@href]")
        candidates = []

        for link in all_links:
            try:
                href = link.get_attribute("href")
                title = link.get_attribute("title")
                aria = link.get_attribute("aria-label")
                text = link.text
            except:
                continue

            if not href or "watch?v=" not in href:
                continue
            if href == current_url:
                continue
            if "&lc=" in href:
                continue

            final_title = title or aria or text
            if not final_title:
                continue

            clean = final_title.strip().lower()

            # ❌ filter player controls
            if "next (shift+n)" in clean or clean == "next":
                continue

            # ❌ filter pure time labels
            if "minute" in clean and "second" in clean and len(clean) < 30:
                continue

            # ❌ filter timestamp links
            if "&t=" in href or "?t=" in href:
                continue

            # ❌ filter comment timestamps
            if "hour ago" in clean or "day ago" in clean:
                continue

            # ❌ very short / UI junk
            if len(final_title.strip()) < 15:
                continue

            candidates.append((final_title.strip(), href))

        if not candidates:
            print("No recommendations found. Retrying after wait...")
            time.sleep(2)  # Reduced from 5 to 2 seconds

            all_links = driver.find_elements(By.XPATH, "//a[@href]")
            candidates = []

            for link in all_links:
                try:
                    href = link.get_attribute("href")
                    title = link.get_attribute("title")
                    aria = link.get_attribute("aria-label")
                    text = link.text
                except:
                    continue

                if not href or "watch?v=" not in href:
                    continue

                final_title = title or aria or text
                if final_title and len(final_title.strip()) >= 15:
                    candidates.append((final_title.strip(), href))

            if not candidates:
                print("Still no recommendations. Using fallback to continue...")
                # Don't break - continue with a fallback
                candidates = [(f"Fallback - Step {step}", current_url)]

        title, next_url = candidates[0]

        print("TITLE:", title)
        print("URL:", next_url)

        with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([step, title, next_url])

        current_url = next_url
        driver.get(next_url)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "ytd-app")))
        time.sleep(1.5)  # Reduced from 3 to 1.5 seconds

    driver.quit()
    print("\nDONE — recommendation walk complete")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        seed_url = sys.argv[1]
    else:
        seed_url = "https://www.youtube.com/watch?v=7kJ6kQznl20"

    scrape_recommendations(seed_url)