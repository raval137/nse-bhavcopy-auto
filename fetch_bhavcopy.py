import datetime
import io
import csv
import time
import requests

# NSE archives serve Full Bhavcopy + Delivery data at this URL
BASE_URL = "https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{}.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/csv,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}


def get_ist_today() -> datetime.date:
  ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
      hours=5, minutes=30
  )
  return ist_now.date()


def fetch_latest_bhavcopy():
  today = get_ist_today()
  session = requests.Session()
  session.headers.update(HEADERS)

  # Try today and look back up to 5 days to handle weekends/market holidays
  for days_back in range(0, 6):
    target_date = today - datetime.timedelta(days=days_back)
    if target_date.weekday() >= 5:  # Skip Saturday (5) & Sunday (6)
      continue

    date_str = target_date.strftime("%d%m%Y")
    url = BASE_URL.format(date_str)
    print(f"Trying {url} ...")

    try:
      resp = session.get(url, timeout=30)
      if resp.status_code == 200 and "DELIV_QTY" in resp.text:
        # Clean extra leading/trailing spaces in headers and values
        reader = csv.reader(io.StringIO(resp.text))
        rows = [[cell.strip() for cell in row] for row in reader if row]

        if len(rows) > 100:
          with open(
              "latest_bhavcopy.csv", "w", newline="", encoding="utf-8"
          ) as f:
            writer = csv.writer(f)
            writer.writerows(rows)
          print(
              f"SUCCESS: Saved {len(rows) - 1} rows for {target_date} to"
              " latest_bhavcopy.csv"
          )
          return
      else:
        print(f"Skipped ({resp.status_code}) or file not ready yet.")
    except Exception as e:
      print(f"Error fetching {date_str}: {e}")

    time.sleep(2)  # Stay polite to NSE servers

  raise RuntimeError("Could not fetch a valid Bhavcopy in the last 5 days.")


if __name__ == "__main__":
  fetch_latest_bhavcopy()
