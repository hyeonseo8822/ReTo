import mysql.connector
from mysql.connector import Error
from datetime import datetime

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '1234',
    'database': 'reto_db',
    'charset': 'utf8mb4'
}

from mysql.connector import errorcode


def get_news_db_connection():
    """reto_db 데이터베이스에 연결을 설정합니다."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        if e.errno == errorcode.ER_BAD_DB_ERROR:
            print(f"오류: 데이터베이스 '{DB_CONFIG['database']}'를 찾을 수 없습니다.")
        else:
            print(f"MySQL 데이터베이스 '{DB_CONFIG['database']}' 연결 오류: {e}")
        return None

def create_favorites_table():
    """
    favorites 테이블을 생성합니다.
    user_id와 news_id에 대한 복합 유니크 인덱스를 추가하여 중복 저장을 방지합니다.
    """
    conn = get_news_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                news_id INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (news_id) REFERENCES news(id) ON DELETE CASCADE,
                UNIQUE (user_id, news_id)
            )
        """)
        conn.commit()
        print("favorites table ensured to exist.")
        return True
    except Error as e:
        print(f"Error creating favorites table: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def add_user(username, password_hash):
    """새로운 사용자를 users 테이블에 추가합니다."""
    conn = get_news_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, password_hash))
        conn.commit()
        return True
    except Error as e:
        print(f"사용자 추가 오류: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_user_by_username(username):
    """사용자 이름으로 users 테이블에서 사용자를 조회합니다."""
    conn = get_news_db_connection()
    if not conn:
        return None
    # 결과를 딕셔너리 형태로 받기 위해 dictionary=True 설정
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        return user
    except Error as e:
        print(f"사용자 조회 오류: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def get_news_by_date(date_str):
    """특정 날짜의 모든 뉴스 기사를 조회합니다."""
    conn = get_news_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM news WHERE date = %s", (date_str,))
        articles = cursor.fetchall()
        return articles
    except Error as e:
        print(f"날짜별 뉴스 조회 오류: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def add_news_articles(articles):
    """여러 뉴스 기사를 news 테이블에 추가합니다. (중복 제외)"""
    conn = get_news_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    try:
        # 중복 삽입을 방지하기 위해 ON DUPLICATE KEY UPDATE를 사용하려면 title에 UNIQUE 인덱스가 필요합니다.
        # 여기서는 간단하게 INSERT IGNORE를 사용합니다. (title 기준 중복 무시)
        # 실제로는 더 정교한 중복 체크가 필요할 수 있습니다.
        sql = "INSERT IGNORE INTO news (title, content, date, source, image_url) VALUES (%s, %s, %s, %s, %s)"
        data_to_insert = [(a.get('title'), a.get('content'), a.get('pubDate', '').split(' ')[0], a.get('link'), a.get('image_url')) for a in articles]
        
        cursor.executemany(sql, data_to_insert)
        conn.commit()
        return True
    except Error as e:
        print(f"뉴스 기사 추가 오류: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_on_this_day_news(limit=5):
    """
    과거의 오늘 날짜에 해당하는 뉴스를 가져옵니다.
    없으면 가장 오래된 뉴스를 가져옵니다.
    """
    conn = get_news_db_connection()
    if not conn:
        return [], "Error"
    cursor = conn.cursor(dictionary=True)

    try:
        today = datetime.today()
        month = today.month
        day = today.day
        current_year = today.year

        # 과거 오늘 날짜의 뉴스 쿼리
        sql = """
            SELECT * FROM news 
            WHERE MONTH(date) = %s AND DAY(date) = %s AND YEAR(date) < %s
            ORDER BY date DESC
            LIMIT %s
        """
        cursor.execute(sql, (month, day, current_year, limit))
        articles = cursor.fetchall()

        if articles:
            # 'On This Day' 뉴스가 있으면 해당 뉴스의 날짜에서 연도를 가져와 제목에 포함
            on_this_day_year = articles[0]['date'].year
            title = f"On This Day: {on_this_day_year}-{month:02d}-{day:02d}"
        else:
            title = "Oldest News"
            oldest_sql = "SELECT * FROM news ORDER BY date ASC LIMIT %s"
            cursor.execute(oldest_sql, (limit,))
            articles = cursor.fetchall()
        
        return articles, title

    except Error as e:
        print(f"과거 뉴스 조회 오류: {e}")
        return [], "Error"

    finally:
        cursor.close()
        conn.close()

def get_oldest_news_from_db():
    """
    DB에서 가장 오래된 뉴스 기사 하나를 가져옵니다.
    """
    conn = get_news_db_connection()
    if not conn:
        return None
    cursor = conn.cursor(dictionary=True)
    try:
        sql = "SELECT date FROM news ORDER BY date ASC LIMIT 1"
        cursor.execute(sql)
        oldest_news = cursor.fetchone()
        return oldest_news
    except Error as e:
        print(f"DB에서 가장 오래된 뉴스 조회 오류: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def get_latest_news_from_db(limit=10):
    """
    DB에서 최신 뉴스를 가져옵니다.
    """
    conn = get_news_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        sql = "SELECT * FROM news ORDER BY date DESC, id DESC LIMIT %s"
        cursor.execute(sql, (limit,))
        articles = cursor.fetchall()
        return articles
    except Error as e:
        print(f"DB에서 최신 뉴스 조회 오류: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def search_news_by_title(keyword):
    """Search for news articles by a keyword in the title."""
    conn = get_news_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        sql = "SELECT * FROM news WHERE title LIKE %s COLLATE utf8mb4_unicode_ci ORDER BY date DESC"
        cursor.execute(sql, ('%' + keyword + '%',))
        articles = cursor.fetchall()
        return articles
    except Error as e:
        print(f"Error searching news by title: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def delete_all_news():
    """Deletes all articles from the news table."""
    conn = get_news_db_connection()
    if not conn:
        print("Could not connect to DB to delete news.")
        return False
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM news")
        conn.commit()
        print(f"{cursor.rowcount} articles deleted from the news table.")
        return True
    except Error as e:
        print(f"Error deleting news: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_all_news_dates():
    """데이터베이스에 있는 모든 뉴스 날짜를 가져옵니다."""
    conn = get_news_db_connection()
    if not conn:
        return []
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT date FROM news ORDER BY date ASC")
        dates = [date[0].strftime('%Y-%m-%d') for date in cursor.fetchall()]
        return dates
    except Error as e:
        print(f"모든 뉴스 날짜 조회 오류: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def save_news_to_favorites(user_id, news_id):
    """사용자가 뉴스를 즐겨찾기에 추가합니다."""
    conn = get_news_db_connection()
    if not conn:
        return False
    cursor = conn.cursor()
    try:
        # ON DUPLICATE KEY UPDATE를 사용하여 중복 저장을 방지합니다.
        # user_id와 news_id가 이미 존재하면 아무것도 하지 않습니다.
        sql = "INSERT INTO favorites (user_id, news_id) VALUES (%s, %s) ON DUPLICATE KEY UPDATE created_at = created_at"
        cursor.execute(sql, (user_id, news_id))
        conn.commit()
        return True
    except Error as e:
        print(f"즐겨찾기 추가 오류: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_favorites_for_user(user_id):
    """특정 사용자가 즐겨찾기한 모든 뉴스 기사를 가져옵니다."""
    conn = get_news_db_connection()
    if not conn:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT n.id, n.title, n.content, n.date, n.source, n.image_url
            FROM news n
            JOIN favorites f ON n.id = f.news_id
            WHERE f.user_id = %s
            ORDER BY f.created_at DESC
        """
        cursor.execute(sql, (user_id,))
        articles = cursor.fetchall()
        return articles
    except Error as e:
        print(f"사용자 즐겨찾기 조회 오류: {e}")
        return []
    finally:
        cursor.close()
        conn.close()
