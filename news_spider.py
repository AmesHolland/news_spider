import os
import time
import random
import datetime
import urllib3
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from fake_useragent import UserAgent

# Selenium imports for USNI News
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

# Disable SSL verification warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# ==========================================
# Common Utilities
# ==========================================

def save_to_excel(data, source_name):
    """Saves the scraped data to an Excel file."""
    if not data:
        print(f"[-] No data found for {source_name}. Skipping save.")
        return

    output_dir = "scraped_news_results"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_source_name = source_name.replace(" ", "_").lower()
    filename = os.path.join(output_dir, f"{safe_source_name}_{timestamp}.xlsx")

    df = pd.DataFrame(data)
    df.to_excel(filename, index=False)
    print(f"[+] Successfully saved {len(data)} articles to: {filename}")


def get_timeframe():
    """Interactive menu to get start and end dates from the user."""
    print("\n--- Timeframe Selection ---")
    print("  1. Scrape the last N days")
    print("  2. Scrape from a specific start date (to today)")
    print("  3. Scrape a specific date range (Start date to End date)")
    
    while True:
        choice = input("Select an option (1, 2, or 3): ").strip()
        now = datetime.datetime.now()
        
        if choice == '1':
            try:
                days = int(input("How many days back? (e.g., 3): "))
                if days > 0:
                    start_date = now - datetime.timedelta(days=days)
                    return start_date, now
                else:
                    print("[-] Please enter a positive number.")
            except ValueError:
                print("[-] Invalid input. Please enter a number.")
                
        elif choice == '2':
            date_str = input("Enter start date (YYYY-MM-DD, e.g., 2025-01-01): ").strip()
            try:
                start_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                return start_date, now
            except ValueError:
                print("[-] Invalid format. Please use YYYY-MM-DD.")
                
        elif choice == '3':
            start_str = input("Enter start date (YYYY-MM-DD): ").strip()
            end_str = input("Enter end date (YYYY-MM-DD): ").strip()
            try:
                start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d")
                end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d")
                # Set end_date to the very end of that day (23:59:59) to include all news of that day
                end_date = end_date.replace(hour=23, minute=59, second=59)
                
                if start_date > end_date:
                    print("[-] Start date cannot be after end date. Please try again.")
                    continue
                return start_date, end_date
            except ValueError:
                print("[-] Invalid format. Please use YYYY-MM-DD.")
                
        else:
            print("[-] Invalid choice. Please enter 1, 2, or 3.")

# ==========================================
# 1. ISA News Spider
# ==========================================

def scrape_isa(start_date, end_date):
    base_url = "https://isa.org.jm/news/"
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
    
    scraped_data = []
    page = 1
    stop_signal = False

    print(f"\n--- Starting ISA News Scraper ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}) ---")

    while not stop_signal and page <= 20:
        list_url = base_url if page == 1 else f"{base_url}page/{page}/"
        print(f"[*] Analyzing list page: {page}")

        try:
            response = requests.get(list_url, headers=headers, timeout=20, verify=False)
            response.raise_for_status()
        except Exception as e:
            print(f"[-] Failed to fetch ISA page {page}: {e}")
            break

        soup = BeautifulSoup(response.text, "lxml")
        news_items = soup.find_all("article", class_=lambda x: x and "post" in x)

        if not news_items:
            break

        for item in news_items:
            date_tag = item.find("span", class_="post_date")
            if not date_tag: continue

            try:
                dt_obj = datetime.datetime.strptime(date_tag.get_text(strip=True), "%d %B %Y")
            except ValueError:
                continue

            if dt_obj > end_date:
                continue # Skip news newer than end_date
                
            if dt_obj < start_date:
                print(f"[!] Reached old news ({dt_obj.strftime('%Y-%m-%d')}). Stopping ISA scraper.")
                stop_signal = True
                break

            title_a = item.find("h4", class_="entry-titles").find("a", href=True) if item.find("h4", class_="entry-titles") else None
            if not title_a: continue

            title = title_a.get_text(strip=True)
            url = urljoin(base_url, title_a.get("href", ""))

            print(f"  -> Fetching details: {title[:40]}...")
            content = ""
            try:
                detail_res = requests.get(url, headers=headers, timeout=25, verify=False)
                detail_soup = BeautifulSoup(detail_res.text, "lxml")
                content_div = detail_soup.find("div", class_="entry-content")
                if content_div:
                    content = "\n".join([p.get_text(strip=True) for p in content_div.find_all("p")])
            except Exception:
                pass

            scraped_data.append({"Source": "ISA News", "Date": dt_obj.strftime("%Y-%m-%d"), "Title": title, "Content": content, "URL": url})
            time.sleep(random.uniform(1, 3))

        page += 1

    return scraped_data


# ==========================================
# 2. Kyodo News Spider
# ==========================================

def scrape_kyodo(start_date, end_date):
    base_url = "https://english.kyodonews.net/list/news/world?page="
    headers = {"User-Agent": "Mozilla/5.0"}
    
    scraped_data = []
    page = 1
    stop_signal = False

    print(f"\n--- Starting Kyodo News Scraper ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}) ---")

    while not stop_signal and page <= 50:
        print(f"[*] Analyzing list page: {page}")
        try:
            response = requests.get(base_url + str(page), headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
        except Exception:
            break

        links = [f"https://english.kyodonews.net{item.select_one('a.m-article-item-ttl__link')['href']}" for item in soup.select("article.m-article-item") if item.select_one("a.m-article-item-ttl__link")]

        if not links:
            break

        for url in links:
            print(f"  -> Fetching details from: {url.split('/')[-1][:40]}...")
            try:
                res = requests.get(url, headers=headers, timeout=15)
                detail_soup = BeautifulSoup(res.text, "html.parser")
                
                date_elem = detail_soup.select_one("time.article-header-info__time")
                dt_obj = datetime.datetime.now()
                if date_elem and "datetime" in date_elem.attrs:
                    dt_obj = datetime.datetime.strptime(date_elem["datetime"].split("T")[0], "%Y-%m-%d")

                if dt_obj > end_date: continue
                if dt_obj < start_date:
                    print(f"[!] Reached old news ({dt_obj.strftime('%Y-%m-%d')}). Stopping Kyodo scraper.")
                    stop_signal = True
                    break

                title = detail_soup.select_one("h1.article-ttl")
                title = title.get_text(strip=True) if title else "No Title"
                content = "\n".join([p.get_text(strip=True) for p in detail_soup.select("div.article-body__inner p")])

                scraped_data.append({"Source": "Kyodo News", "Date": dt_obj.strftime("%Y-%m-%d"), "Title": title, "Content": content, "URL": url})
                time.sleep(random.uniform(0.5, 1.5))
            except Exception:
                pass

        page += 1

    return scraped_data


# ==========================================
# 3. USNI News Spider (Selenium)
# ==========================================

def scrape_usni(start_date, end_date):
    print(f"\n--- Starting USNI News Scraper ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}) ---")
    print("[*] Initializing background browser (this may take a moment)...")
    
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--blink-settings=imagesEnabled=false")
    
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    except Exception as e:
        print(f"[-] Failed to initialize Chrome WebDriver: {e}")
        return []

    scraped_data = []
    page = 1
    stop_signal = False

    try:
        while not stop_signal and page <= 50:
            url = "https://news.usni.org/latest" if page == 1 else f"https://news.usni.org/latest/page/{page}"
            print(f"[*] Analyzing list page: {page}")
            driver.get(url)
            
            try:
                WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "article")))
            except:
                break

            soup = BeautifulSoup(driver.page_source, "html.parser")
            links = []
            for article in soup.find_all("article"):
                title_tag = article.find(["h2", "h3"], class_=lambda c: c and ("title" in c.lower() or "post" in c.lower()))
                if title_tag and title_tag.find("a"):
                    news_url = title_tag.find("a")["href"]
                    if not news_url.startswith("http"): news_url = f"https://news.usni.org{news_url}"
                    links.append((title_tag.get_text(strip=True), news_url))

            for title, news_url in links:
                print(f"  -> Fetching details: {title[:40]}...")
                driver.get(news_url)
                time.sleep(random.uniform(1, 2))
                detail_soup = BeautifulSoup(driver.page_source, "html.parser")

                dt_obj = datetime.datetime.now()
                date_tag = detail_soup.find("div", class_="meta56__item meta56__date")
                
                if date_tag:
                    raw_date = date_tag.get_text(strip=True)
                    for fmt in ["%B %d, %Y %I:%M %p", "%B %d, %Y", "%b %d, %Y %I:%M %p", "%b %d, %Y"]:
                        try:
                            dt_obj = datetime.datetime.strptime(raw_date, fmt)
                            break
                        except:
                            pass

                if dt_obj > end_date: continue
                if dt_obj < start_date:
                    print(f"[!] Reached old news ({dt_obj.strftime('%Y-%m-%d')}). Stopping USNI scraper.")
                    stop_signal = True
                    break

                content = ""
                for tag in detail_soup.find_all("div", class_=lambda c: c and ("content" in c.lower() or "entry" in c.lower())):
                    paras = tag.find_all("p")
                    if paras:
                        content = "\n".join([p.get_text(strip=True) for p in paras])
                        break

                scraped_data.append({"Source": "USNI News", "Date": dt_obj.strftime("%Y-%m-%d"), "Title": title, "Content": content, "URL": news_url})

            page += 1
    finally:
        driver.quit()

    return scraped_data


# ==========================================
# 4. MarineLink Spider
# ==========================================

def scrape_marinelink(start_date, end_date):
    print(f"\n--- Starting MarineLink Scraper ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}) ---")
    ua = UserAgent()
    base_sitemap_url = "https://www.marinelink.com/news/sitemaparchive/"
    
    scraped_data = []
    current_check_date = end_date

    while True:
        year_str = current_check_date.strftime("%Y")
        month_str = current_check_date.strftime("%m")
        url = f"{base_sitemap_url}{year_str}{month_str}"
        print(f"[*] Parsing sitemap for: {year_str}-{month_str}")
        print(f"    Checking URL: {url}")
        
        # 强化版 Headers，尽最大可能模拟真实浏览器
        headers = {
            "User-Agent": ua.random,
            "Referer": "https://www.marinelink.com/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0"
        }
        
        try:
            # 增加 verify=False 以防 SSL 证书校验导致的问题
            html_source = fetch_sitemap_with_selenium(url)
            soup = BeautifulSoup(html_source, "xml")
            print(soup.prettify()[:2000])  # 打印前500字符检查内容
            urls = soup.find_all("url")
            urls.reverse() # Parse from newest to oldest
            


            stop_signal = False
            for url_tag in urls:
                loc = url_tag.find("loc")
                if not loc: continue
                link = loc.get_text(strip=True)

                date_tag = url_tag.find("news:publication_date")
                dt_obj = datetime.datetime.now()
                if date_tag:
                    try:
                        dt_obj = datetime.datetime.strptime(date_tag.get_text(strip=True)[:10], "%Y-%m-%d")
                    except:
                        pass

                if dt_obj > end_date: continue
                if dt_obj < start_date:
                    print(f"[!] Reached old news in sitemap ({dt_obj.strftime('%Y-%m-%d')}). Moving to completion.")
                    stop_signal = True
                    break

                title_tag = url_tag.find("news:title")
                title = title_tag.get_text(strip=True) if title_tag else "No Title"

                print(f"  -> Fetching details: {title[:40]}...")
                try:
                    detail_res = requests.get(link, headers=headers, timeout=20)
                    detail_soup = BeautifulSoup(detail_res.text, "html.parser")
                    content_div = detail_soup.find("div", itemprop="text", class_="fr-view")
                    content = "\n".join([p.get_text(strip=True) for p in content_div.find_all("p")]) if content_div else detail_soup.find("article").get_text(strip=True) if detail_soup.find("article") else ""

                    scraped_data.append({"Source": "MarineLink", "Date": dt_obj.strftime("%Y-%m-%d"), "Title": title, "Content": content, "URL": link})
                    time.sleep(random.uniform(1, 3))
                except Exception:
                    pass

            if stop_signal: break

        except Exception as e:
            # 关键修改：把真实的错误原因打印出来，方便排查
            print(f"[-] Fetch failed for {year_str}-{month_str}. Real Error: {e}")
            print("    Skipping this month...")

        # Stop condition: if we have checked the month containing the start_date, we are done
        if current_check_date.year == start_date.year and current_check_date.month == start_date.month:
            break
            
        # Move to previous month
        current_check_date = current_check_date.replace(day=1) - datetime.timedelta(days=1)

    return scraped_data
def fetch_sitemap_with_selenium(url):
    """使用 Selenium 绕过高级反爬获取 XML 源码"""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--no-sandbox")
    # 伪装 UA
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        driver.get(url)
        # 等待页面加载（如果是 Cloudflare 盾，可能需要几秒钟验证）
        time.sleep(3) 
        page_source = driver.page_source
        return page_source
    finally:
        driver.quit()

# ==========================================
# Interactive CLI Menu
# ==========================================

def main():
    while True:
        print("\n=====================================================")
        print("        MARITIME NEWS SCRAPER TOOL                   ")
        print("=====================================================")
        print("Available News Sources:")
        print("  1. ISA News (International Seabed Authority)")
        print("  2. Kyodo News (World News)")
        print("  3. USNI News (US Naval Institute)")
        print("  4. MarineLink")
        print("  5. All of the above")
        print("  0. Exit Program")
        
        try:
            choice = input("\nSelect an option (0-5): ").strip()
            if not choice.isdigit() or not (0 <= int(choice) <= 5):
                print("[-] Invalid choice. Please enter a number between 0 and 5.")
                continue
            
            choice = int(choice)
        except ValueError:
            print("[-] Invalid input. Please enter a number.")
            continue

        if choice == 0:
            print("\nExiting program. Goodbye!")
            break

        # Timeframe selection Loop (with MarineLink Pre-check)
        while True:
            start_date, end_date = get_timeframe()
            
            # If everything is okay, break the timeframe loop and start scraping
            break

        all_data = []
        
        if choice in [1, 5]:
            isa_data = scrape_isa(start_date, end_date)
            all_data.extend(isa_data)
            if choice != 5: save_to_excel(isa_data, "ISA_News")

        if choice in [2, 5]:
            kyodo_data = scrape_kyodo(start_date, end_date)
            all_data.extend(kyodo_data)
            if choice != 5: save_to_excel(kyodo_data, "Kyodo_News")

        if choice in [3, 5]:
            usni_data = scrape_usni(start_date, end_date)
            all_data.extend(usni_data)
            if choice != 5: save_to_excel(usni_data, "USNI_News")

        if choice in [4, 5]:
            marinelink_data = scrape_marinelink(start_date, end_date)
            all_data.extend(marinelink_data)
            if choice != 5: save_to_excel(marinelink_data, "MarineLink")

        if choice == 5:
            save_to_excel(all_data, "All_Combined_Sources")

        print("\n=====================================================")
        print("                 TASK COMPLETED                      ")
        print("=====================================================")
        print("Returning to main menu...\n")

if __name__ == "__main__":
    main()