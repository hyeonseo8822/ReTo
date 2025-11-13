import requests
from datetime import datetime
from backend.db_handler import get_news_by_date, add_news_articles

API_KEY = 'pub_4e936e69ad3f4721bbb1f24215010d21'
NEWS_API_URL = 'https://newsdata.io/api/1/news'

def get_news_for_date(date_str):
    """특정 날짜의 뉴스를 가져옵니다. DB 우선 조회 후, 없으면 API 호출 및 저장."""
    
    # 1. DB에서 해당 날짜의 뉴스 조회
    articles = get_news_by_date(date_str)
    if articles:
        print(f"{date_str} 날짜의 뉴스를 DB에서 불러옵니다.")
        return articles

    # 2. DB에 뉴스가 없으면 API 호출
    print(f"{date_str} 날짜의 뉴스가 DB에 없어 API를 호출합니다.")
    params = {
        'apikey': API_KEY,
        'language': 'en', # 영어 뉴스를 검색
        'date': date_str
    }
    try:
        response = requests.get(NEWS_API_URL, params=params)
        response.raise_for_status()  # HTTP 오류 발생 시 예외 발생
        data = response.json()
        
        api_articles = data.get('results', [])
        
        if not api_articles:
            print("API에서 해당 날짜의 뉴스를 찾을 수 없습니다.")
            return []

        # 3. API로 가져온 뉴스를 DB에 저장
        # NewsData.io의 pubDate 형식이 'YYYY-MM-DD HH:MM:SS' 이므로 날짜만 추출
        for article in api_articles:
            if article.get('pubDate'):
                article['pubDate'] = article['pubDate'].split(' ')[0]

        add_news_articles(api_articles)
        print(f"{len(api_articles)}개의 뉴스를 DB에 저장했습니다.")
        
        return api_articles

    except requests.exceptions.RequestException as e:
        print(f"API 요청 중 오류 발생: {e}")
        return []
    except Exception as e:
        print(f"뉴스 처리 중 알 수 없는 오류 발생: {e}")
        return []

def fetch_and_save_latest_news():
    """API에서 최신 뉴스를 가져와 DB에 저장합니다."""
    print("최신 뉴스 동기화를 시작합니다.")
    params = {
        'apikey': API_KEY,
        'language': 'en',
    }
    try:
        response = requests.get(NEWS_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        api_articles = data.get('results', [])
        
        if api_articles:
            for article in api_articles:
                if article.get('pubDate'):
                    article['pubDate'] = article['pubDate'].split(' ')[0]
            add_news_articles(api_articles) # 가져온 뉴스를 DB에 저장
            print(f"{len(api_articles)}개의 최신 뉴스를 DB에 저장했습니다.")
        else:
            print("API에서 새로운 뉴스를 찾지 못했습니다.")

    except requests.exceptions.RequestException as e:
        print(f"API 요청 중 오류 발생: {e}")
    except Exception as e:
        print(f"뉴스 처리 중 알 수 없는 오류 발생: {e}")