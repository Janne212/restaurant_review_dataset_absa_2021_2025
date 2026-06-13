import time
import hashlib
import re
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd

# ====================== PATH ======================
OUTPUT = "google_maps_reviews.csv"
URLS = "urls.csv"

# ====================== CẤU HÌNH ======================
HASH_REVIEWER_NAMES = True
USE_HEADLESS = False
MAX_WORKERS = 3
SCROLL_PAUSE = 2
MAX_SCROLL_ATTEMPTS = 200
NO_NEW_REVIEW_THRESHOLD = 15
# ======================================================


def parse_relative_date(text: str) -> datetime:
    now = datetime.now()
    text = text.lower().replace("edited", "").replace("chỉnh sửa", "").strip()
    match = re.search(r"(\d+)", text)
    num = int(match.group(1)) if match else 1

    if any(x in text for x in ["năm", "year"]):       return now - timedelta(days=num * 365)
    if any(x in text for x in ["tháng", "month"]):    return now - timedelta(days=num * 30)
    if any(x in text for x in ["tuần", "week"]):      return now - timedelta(weeks=num)
    if any(x in text for x in ["ngày", "day"]):       return now - timedelta(days=num)
    if any(x in text for x in ["giờ", "hour"]):       return now - timedelta(hours=num)
    return now - timedelta(days=30)


def open_reviews_tab(driver: webdriver.Chrome, wait: WebDriverWait) -> bool:
    """Mở tab 'Bài đánh giá' trên trang Google Maps."""
    print("Đang thử mở tab Bài đánh giá...")
    try:
        tab = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(@role,'tab') and (contains(.,'Bài đánh giá') or contains(.,'Reviews'))]")))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tab)
        time.sleep(0.8)
        driver.execute_script("arguments[0].click();", tab)
        print("Mở tab thành công")
        time.sleep(3)
        return True
    except Exception:
        print("Mở tab không thành công")  

    print("Refresh và thử lại...")
    driver.refresh()
    time.sleep(4)
    try:
        tab = wait.until(EC.element_to_be_clickable((
            By.XPATH, "//button[contains(@role,'tab') and contains(.,'Bài đánh giá')]"
        )))
        driver.execute_script("arguments[0].click();", tab)
        print("Mở tab sau refresh thành công.")
        time.sleep(3)
        return True
    except Exception:
        print("Không mở được tab.")
        return False


def get_scroll_container(driver: webdriver.Chrome, wait: WebDriverWait) -> webdriver.remote.webelement.WebElement:
    """Lấy container cuộn chứa danh sách review."""
    print("Đang tìm container cuộn review...")
    try:
        container = wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class,'m6QErb') and contains(@class,'DxyBCb')]")))
        if container.find_elements(By.CLASS_NAME, "jftiEf"):
            print("Tìm thấy container")
            return container
    except Exception:
        print("Không tìm thấy container")

    try:
        container = driver.find_element(By.XPATH, "//div[.//div[contains(@class,'jftiEf')]]")
        print("Fallback container thành công.")
        return container
    except Exception:
        print("Dùng body thay thế.")
        return driver.find_element(By.TAG_NAME, "body")


def switch_to_newest_sort(driver: webdriver.Chrome, wait: WebDriverWait) -> bool:
    """Phần chuyển sang 'Mới nhất'"""
    print("Đang chuyển sang sắp xếp Mới nhất...")
    try:
        sort_btn = wait.until(EC.element_to_be_clickable((
            By.XPATH, "//button[contains(@class,'HQzyZ') or contains(@aria-label,'Phù hợp nhất') or contains(.,'Phù hợp nhất')]"
        )))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", sort_btn)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", sort_btn)
        print("Đã click nút sắp xếp")
        time.sleep(3)

        newest_option = wait.until(EC.element_to_be_clickable((
            By.XPATH, "//div[contains(@class,'fxNQSd')]//div[contains(.,'Mới nhất') or contains(.,'Mới nhất') or contains(.,'Newest')]"
        )))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", newest_option)
        driver.execute_script("arguments[0].click();", newest_option)
        print("ĐÃ CHUYỂN SANG MỚI NHẤT")
        time.sleep(4)
        return True
    except Exception as e:
        print(f"Không chuyển được sang Mới nhất: {e}")
        try:
            print("Thử fallback click lại menu...")
            sort_btn = driver.find_element(By.XPATH, "//button[contains(@class,'HQzyZ')]")
            driver.execute_script("arguments[0].click();", sort_btn)
            time.sleep(2)
            newest_option = driver.find_element(By.XPATH, "//div[contains(@class,'fxNQSd')]//div[contains(.,'Mới nhất')]")
            driver.execute_script("arguments[0].click();", newest_option)
            print("Fallback thành công - ĐÃ CHUYỂN SANG MỚI NHẤT")
            time.sleep(4)
            return True
        except:
            return False


def scrape_one_restaurant(url: str) -> list[dict]:
    """
        - Crawl toàn bộ review (2021–2026) của một nhà hàng từ Google Maps.
        - Hiện tại vẫn lấy review năm 2026 để tránh số lượng review năm 2026 quá nhiều, dẫn đến chạm ngưỡng NO_NEW_REVIEW_THRESHOLD
        - Sẽ loại bỏ ngay lập tức sau khi hoàn thành công việc crawl
    """
    if "hl=vi" not in url.lower():
        url += ("&" if "?" in url else "?") + "hl=vi"

    options = Options()
    if USE_HEADLESS:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    wait = WebDriverWait(driver, 20)

    try:
        driver.get(url)
        time.sleep(4)

        restaurant_name = wait.until(EC.presence_of_element_located((By.TAG_NAME, "h1"))).text.strip()

        try:
            venue_type = driver.find_element(
                By.XPATH,
                "//span//button[contains(@class,'DkEaL')]"
            ).text.strip()

        except Exception:
            venue_type = "Không tìm thấy"

        try:
            address = (
                driver.find_element(By.XPATH, "//button[contains(@data-item-id,'address')]")
                .get_attribute("aria-label")
                .replace("Address:", "").replace("Địa chỉ:", "").strip()
            )
        except Exception:
            address = "Không tìm thấy"

        print(f"Nhà hàng : {restaurant_name}")
        print(f"Loại hình nhà hàng : {venue_type}")
        print(f"Địa chỉ  : {address}")

        driver.refresh()
        time.sleep(5)

        if not open_reviews_tab(driver, wait):
            return []

        switch_to_newest_sort(driver, wait)
        scroll_container = get_scroll_container(driver, wait)

        reviews_data = []
        last_count = 0
        no_new_count = 0
        attempts = 0

        while attempts < MAX_SCROLL_ATTEMPTS:
            # Mở rộng các review bị cắt ngắn
            for btn in driver.find_elements(By.XPATH, "//button[contains(@class,'w8nwRe')]"):
                try:
                    if any(w in btn.text for w in ["Xem thêm", "More"]):
                        driver.execute_script("arguments[0].click();", btn)
                except Exception:
                    pass

            review_elements = driver.find_elements(By.CLASS_NAME, "jftiEf")
            new_reviews = 0
            should_stop = False

            for elem in review_elements[last_count:]:
                try:
                    reviewer_raw = elem.find_element(By.XPATH, ".//div[contains(@class,'d4r55')]").text.strip()
                    reviewer     = hashlib.md5(reviewer_raw.encode()).hexdigest() if HASH_REVIEWER_NAMES else reviewer_raw
                    content      = elem.find_element(By.XPATH, ".//span[contains(@class,'wiI7pd')]").text.strip()
                    rating       = float(elem.find_element(By.XPATH, ".//span[contains(@aria-label,'sao')]").get_attribute("aria-label").split()[0])
                    time_text    = elem.find_element(By.XPATH, ".//span[contains(@class,'rsqaWe')]").text.strip()
                    review_date  = parse_relative_date(time_text)

                    food = service = atmosphere = None
                    for sub in elem.find_elements(By.XPATH, ".//span[contains(@class,'RfDO5c')]//span"):
                        txt = sub.text.strip()
                        try:
                            if   any(k in txt for k in ["Đồ ăn:", "Food:"]):               food       = float(txt.split(":")[-1].strip())
                            elif any(k in txt for k in ["Dịch vụ:", "Service:"]):          service    = float(txt.split(":")[-1].strip())
                            elif any(k in txt for k in ["Bầu không khí:", "Atmosphere:"]): atmosphere = float(txt.split(":")[-1].strip())
                        except Exception:
                            pass
         
                    if 2021 <= review_date.year <= 2026:  
                        reviews_data.append({
                            "restaurant_name":   restaurant_name,
                            "venue_type":        venue_type,
                            "address":           address,
                            "reviewer":          reviewer,
                            "content":           content,
                            "rating":            rating,
                            "food_rating":       food,
                            "service_rating":    service,
                            "atmosphere_rating": atmosphere,
                            "year":       review_date.year,
                        })
                        new_reviews += 1
                        print(reviews_data[1])
                    else:
                        should_stop = True
                except Exception:
                    continue

            last_count = len(review_elements)
            attempts += 1

            driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
            time.sleep(SCROLL_PAUSE)

            print(f"Cuộn {attempts:3d} | Reviews: {len(reviews_data):5d} | {restaurant_name}")

            no_new_count = 0 if new_reviews > 0 else no_new_count + 1
            if no_new_count >= NO_NEW_REVIEW_THRESHOLD or should_stop:
                print("Dừng cuộn (đã lấy hết review 2021–2026).")
                break

        print(f"Hoàn thành {restaurant_name} → {len(reviews_data)} reviews\n")
        return reviews_data

    except Exception as e:
        print(f"Lỗi {restaurant_name if 'restaurant_name' in locals() else url}: {e}")
        return []
    finally:
        driver.quit()


if __name__ == "__main__":
    with open(URLS, "r", encoding="utf-8") as f:
        urls = [
            line.strip().strip('"')
            for line in f
            if line.strip().strip('"').startswith("http")
        ]

    all_reviews: list[dict] = []

    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] Đang xử lý...")
        all_reviews.extend(scrape_one_restaurant(url))
        time.sleep(5)

    if all_reviews:
        df = pd.DataFrame(all_reviews)
        df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
        print(f"\nHOÀN TẤT! Tổng {len(all_reviews)} reviews đã được lưu.")
    else:
        print("Không lấy được review nào.")
