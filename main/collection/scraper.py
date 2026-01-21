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
    
    # 🚀 BALANCED PERFORMANCE MODE (speed + reliability)
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-notifications")
    options.add_argument("--mute-audio")
    options.add_argument("--disable-logging")
    options.add_argument("--log-level=3")
    
    # Disable images only (keep JavaScript for YouTube's dynamic content)
    prefs = {
        "profile.managed_default_content_settings.images": 2,
        "profile.default_content_setting_values.notifications": 2,
    }
    options.add_experimental_option("prefs", prefs)
    
    # CRITICAL: Use 'eager' not 'none' - YouTube needs some JS to execute
    options.page_load_strategy = 'eager'

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    
    driver.set_page_load_timeout(15)
    wait = WebDriverWait(driver, 10)

    # Write CSV header
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["step", "title", "url"])

    # Load seed video
    print(f"\n🎯 Starting from: {seed_url}")
    driver.get(seed_url)
    
    # CRITICAL: Wait for YouTube's app to load
    try:
        wait.until(EC.presence_of_element_located((By.TAG_NAME, "ytd-app")))
        time.sleep(1.5)  # Extra time for recommendations to load
    except:
        print("⚠️ Warning: YouTube app not detected, continuing anyway...")
        time.sleep(2)

    current_url = seed_url

    for step in range(max_steps):
        print(f"Step {step:02d}", end=" ", flush=True)

        # Scroll to load recommendations
        driver.execute_script("window.scrollBy(0, 600);")
        time.sleep(0.4)  # Give time for lazy loading

        # Try multiple selectors (YouTube changes these frequently)
        candidates = []
        
        # Method 1: Direct video title links (most reliable)
        try:
            video_links = driver.find_elements(By.CSS_SELECTOR, "a#video-title")
            for link in video_links[:20]:
                try:
                    href = link.get_attribute("href")
                    title = link.get_attribute("title")
                    
                    if not href or "watch?v=" not in href:
                        continue
                    if href == current_url:
                        continue
                    if not title or len(title.strip()) < 10:
                        continue
                    
                    # Clean the URL (remove timestamps)
                    if "&t=" in href or "?t=" in href:
                        href = href.split("&t=")[0].split("?t=")[0]
                    
                    candidates.append((title.strip(), href))
                    
                    if len(candidates) >= 5:
                        break
                except:
                    continue
        except Exception as e:
            print(f"[Method 1 failed: {e}]", end=" ")

        # Method 2: Alternative selector (backup)
        if not candidates:
            try:
                video_links = driver.find_elements(By.CSS_SELECTOR, "ytd-compact-video-renderer a#video-title-link")
                for link in video_links[:20]:
                    try:
                        href = link.get_attribute("href")
                        title = link.get_attribute("aria-label") or link.text
                        
                        if href and "watch?v=" in href and href != current_url and len(title) >= 10:
                            candidates.append((title.strip(), href))
                            if len(candidates) >= 5:
                                break
                    except:
                        continue
            except Exception as e:
                print(f"[Method 2 failed: {e}]", end=" ")

        # Method 3: XPath fallback (most aggressive)
        if not candidates:
            try:
                all_links = driver.find_elements(By.XPATH, "//a[@href]")
                for link in all_links:
                    try:
                        href = link.get_attribute("href")
                        if not href or "watch?v=" not in href or href == current_url:
                            continue
                        
                        title = (
                            link.get_attribute("title") or 
                            link.get_attribute("aria-label") or 
                            link.text
                        )
                        
                        if not title or len(title.strip()) < 10:
                            continue
                        
                        # Filter out UI elements
                        title_lower = title.lower()
                        if any(x in title_lower for x in ["next", "previous", "subscribe", "ago", "minute", "hour"]):
                            continue
                        
                        candidates.append((title.strip(), href))
                        
                        if len(candidates) >= 3:
                            break
                    except:
                        continue
            except Exception as e:
                print(f"[Method 3 failed: {e}]", end=" ")

        # LAST RESORT: Wait and retry once
        if not candidates:
            print("[⏳ Retrying...]", end=" ")
            time.sleep(1.5)
            driver.execute_script("window.scrollBy(0, 800);")
            time.sleep(1)
            
            try:
                video_links = driver.find_elements(By.CSS_SELECTOR, "a[href*='watch?v=']")
                for link in video_links[:30]:
                    try:
                        href = link.get_attribute("href")
                        title = link.get_attribute("title") or link.text
                        
                        if href and "watch?v=" in href and href != current_url and title and len(title) >= 10:
                            candidates.append((title.strip(), href))
                            break
                    except:
                        continue
            except:
                pass
        
        # If still nothing, use fallback
        if not candidates:
            print("❌ No videos found!", end=" ")
            title = f"Fallback {step}"
            next_url = current_url
        else:
            title, next_url = candidates[0]
            print(f"✓ {title[:50]}...")

        # Save to CSV
        with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([step, title, next_url])

        # Navigate to next video
        if next_url != current_url:
            current_url = next_url
            driver.get(next_url)
            
            # Wait for page to load
            try:
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "ytd-app")))
                time.sleep(0.8)  # Brief wait for recommendations
            except:
                time.sleep(1.2)  # Fallback wait
        else:
            print("⚠️ Stuck on same video, stopping...")
            break

    driver.quit()
    print("\n✅ Scraping complete!")


if __name__ == "__main__":
    import sys
    seed_url = sys.argv[1] if len(sys.argv) > 1 else "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    
    start = time.time()
    scrape_recommendations(seed_url)
    elapsed = (time.time() - start) / 60
    print(f"\n⏱️ Total time: {elapsed:.1f} minutes")
    print(f"📊 Average: {elapsed*60/50:.1f} seconds per video")