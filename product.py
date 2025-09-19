# ------------------- IMPORTS -------------------
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

from textblob import TextBlob
import mysql.connector
from mysql.connector import Error
import matplotlib.pyplot as plt
import sys

# ------------------- MYSQL SETUP -------------------
MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = "Jothika@2005"  
DB_NAME = "dynamic_reviews_db"

try:
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    cursor.execute(f"USE {DB_NAME}")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INT AUTO_INCREMENT PRIMARY KEY,
            review_text TEXT,
            sentiment VARCHAR(10)
        )
    """)
    print("✅ MySQL database and table ready!")
except Error as e:
    print(f"⚠️ Error connecting to MySQL: {e}")
    conn = None

# ------------------- USER INPUT -------------------
url = input("🌐 Enter the product/review page URL: ").strip()

# ------------------- SELENIUM SETUP -------------------
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
driver.get(url)

# Wait for page to load
time.sleep(3)

# ------------------- SCRAPING LOGIC -------------------
reviews = []

# Case 1: books.toscrape.com (book titles)
if "books.toscrape.com" in url:
    book_elements = driver.find_elements(By.XPATH, '//article[@class="product_pod"]/h3/a')
    reviews = [book.get_attribute("title").strip() for book in book_elements]

# Case 2: Amazon reviews (sample XPaths)
elif "amazon" in url:
    try:
        reviews_elements = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.XPATH, '//span[@data-hook="review-body"]'))
        )
        reviews = [r.text.strip() for r in reviews_elements if r.text.strip()]
    except:
        print("⚠️ Could not fetch Amazon reviews.")

# Case 3: Flipkart reviews (sample XPaths)
elif "flipkart" in url:
    try:
        reviews_elements = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.XPATH, '//div[@class="_6K-7Co"]'))
        )
        reviews = [r.text.strip() for r in reviews_elements if r.text.strip()]
    except:
        print("⚠️ Could not fetch Flipkart reviews.")

driver.quit()

# ------------------- EXIT IF NO REVIEWS -------------------
if not reviews:
    print("❌ No reviews found on this page. Exiting program.")
    sys.exit()

print("✅ Extracted Reviews:")
for i, r in enumerate(reviews, 1):
    print(f"{i}. {r}")

# ------------------- SENTIMENT ANALYSIS -------------------
sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}

for review in reviews:
    polarity = TextBlob(review).sentiment.polarity
    if polarity > 0:
        sentiment = "positive"
        sentiment_counts["positive"] += 1
    elif polarity < 0:
        sentiment = "negative"
        sentiment_counts["negative"] += 1
    else:
        sentiment = "neutral"
        sentiment_counts["neutral"] += 1

    # Save to MySQL
    if conn:
        try:
            cursor.execute(
                "INSERT INTO reviews (review_text, sentiment) VALUES (%s, %s)", 
                (review, sentiment)
            )
        except Error as e:
            print(f"⚠️ Failed to insert review: {e}")

if conn:
    conn.commit()
    print("✅ Reviews saved to MySQL database!")

# ------------------- VISUALIZATION -------------------
plt.figure(figsize=(6,4))
plt.bar(sentiment_counts.keys(), sentiment_counts.values(), color=["green", "red", "gray"])
plt.title("Sentiment Analysis of Reviews", fontsize=14, weight="bold")
plt.xlabel("Sentiment", fontsize=12)
plt.ylabel("Number of Reviews", fontsize=12)

for i, count in enumerate(sentiment_counts.values()):
    plt.text(i, count + 0.1, str(count), ha="center", fontsize=10, weight="bold")

plt.show()

# ------------------- CLOSE MYSQL CONNECTION -------------------
if conn:
    cursor.close()
    conn.close()