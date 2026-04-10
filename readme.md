# 🌊 Maritime News Scraper

This tool automatically scrapes the latest news and updates from authoritative maritime and international news websites, organizing the extracted data into structured Excel spreadsheets for easy analysis and visualization.

## ⚙️ Prerequisites

Before running the scraper for the first time, please ensure your system meets the following requirements:

1. **Python Installation:** Ensure you have Python 3.8 or a newer version installed.
2. **Google Chrome:** The program uses a background Chrome browser to bypass certain web protections, so Chrome must be installed on your machine.
3. **Install Dependencies:** Open your terminal (Mac/Linux) or Command Prompt (Windows) and run the following command to install the required Python libraries:
   ```bash
   pip install requests beautifulsoup4 pandas openpyxl selenium webdriver-manager fake-useragent lxml
   ```

## 🚀 How to Use

The tool features a simple, interactive command-line menu.

1. **Start the Program:** Open your terminal in the folder containing the script and run:
   ```bash
   python news_spider.py
   ```
2. **Select News Source:**
   The screen will display 5 options. Type the corresponding **number (1-5)** and press Enter:
   * `1` - ISA News (International Seabed Authority)
   * `2` - Kyodo News (World News)
   * `3` - USNI News (US Naval Institute)
   * `4` - MarineLink
   * `5` - Scrape all of the above
3. **Select Timeframe:**
   Next, the program will ask for the date range. Choose how far back you want to scrape:
   * `1` - **Last N days** (e.g., enter `3` for the last 3 days).
   * `2` - **Specific Start Date to Today** (Format: `YYYY-MM-DD`, e.g., `2025-01-01`).
   * `3` - **Specific Date Range** (Enter both a start and an end date).

Once configured, the program will run in the background and print its progress to the screen.

## 📁 Output & Results

When the screen displays `TASK COMPLETED`, the scraping process is finished.
* The program will automatically create a new folder named `scraped_news_results` in your current directory.
* All scraped data will be saved as **Excel (.xlsx)** files, named by the source and timestamp. You can open these files to view the Title, Date, Content, and Source URL of each article.

## ⚠️ Important Notes

1. **Network Dependence:** Scraping speed heavily relies on your internet connection to these international servers.
2. **Anti-Bot Protections (MarineLink):** Modern websites (especially MarineLink) use aggressive Web Application Firewalls (like Cloudflare). If the console reports that MarineLink failed or skipped a month, it is likely due to these security blocks. It is recommended to rely on the first 3 sources for maximum stability.
3. **Safe Exit:** You can type `0` at any main menu prompt to safely exit the program.
```