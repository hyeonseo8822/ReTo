from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from backend.news_api import get_news_for_date, fetch_and_save_latest_news
from backend.db_handler import add_user, get_user_by_username, get_on_this_day_news, get_latest_news_from_db, search_news_by_title, get_oldest_news_from_db, get_all_news_dates, create_favorites_table, save_news_to_favorites, get_favorites_for_user
from werkzeug.security import generate_password_hash, check_password_hash
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24)


@app.route("/")
def index():
    latest_articles = get_latest_news_from_db()

    # DB에 최신 뉴스가 없거나, 가장 최신 뉴스의 날짜가 오늘이 아닌 경우
    if not latest_articles or latest_articles[0]['date'].strftime('%Y-%m-%d') != datetime.today().strftime('%Y-%m-%d'):
        # 최신 뉴스를 동기적으로 가져와 DB에 저장하고 결과를 받아옴
        fetch_and_save_latest_news()
        # 최신 뉴스를 다시 가져옴
        latest_articles = get_latest_news_from_db()

    latest_news_date = latest_articles[0]['date'].strftime('%Y-%m-%d') if latest_articles else 'N/A'

    # 과거의 오늘 뉴스 가져오기
    past_articles, past_title = get_on_this_day_news()
    
    if past_articles: # Check if any articles were returned
        right_column_date = past_articles[0]['date'].strftime('%Y-%m-%d')
    else:
        right_column_date = 'N/A'
    
    return render_template(
        "index.html", 
        latest_articles=latest_articles,
        past_articles=past_articles,
        past_title=past_title,
        latest_news_date=latest_news_date,
        right_column_date=right_column_date
    )

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash('비밀번호가 일치하지 않습니다!', 'danger')
            return redirect(url_for('register'))

        user = get_user_by_username(username)
        if user:
            flash('이미 존재하는 사용자 이름입니다!', 'warning')
            return redirect(url_for('register'))

        # 비밀번호 해싱
        password_hash = generate_password_hash(password)
        
        if add_user(username, password_hash):
            flash('회원가입이 완료되었습니다. 로그인해주세요.', 'success')
            return redirect(url_for('login'))
        else:
            flash('회원가입에 실패했습니다. 다시 시도해주세요.', 'danger')
            return redirect(url_for('register'))

    return render_template("register.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = get_user_by_username(username)

        if user and check_password_hash(user['password'], password):
            # 로그인 성공: 세션에 사용자 정보 저장
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('사용자 이름 또는 비밀번호가 올바르지 않습니다.', 'danger')
            return redirect(url_for('login'))

    return render_template("login.html")

@app.route('/mypage')
def mypage():
    if 'user_id' in session:
        user_id = session['user_id']
        favorite_articles = get_favorites_for_user(user_id)
        return render_template("mypage.html", articles=favorite_articles)
    else:
        flash('이 페이지에 접근하려면 로그인이 필요합니다.', 'warning')
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    # 세션에서 사용자 정보 제거
    session.pop('user_id', None)
    session.pop('username', None)
    flash('로그아웃되었습니다.', 'info')
    return redirect(url_for('index'))

@app.route('/search', methods=['GET', 'POST'])
def search():
    if request.method == 'POST':
        date_str = request.form.get('news_date')
        if not date_str:
            flash('날짜를 선택해주세요.', 'warning')
            return redirect(url_for('index'))

        articles = get_news_for_date(date_str)
        return render_template('news.html', articles=articles, date=date_str)
    else: 
        query = request.args.get('query', '')
        print(f"Searching for: {query}")
        articles = search_news_by_title(query)
        print(f"Found {len(articles)} articles.")
        return render_template('search.html', query=query, articles=articles)

@app.route('/news_dates')
def news_dates():
    dates = get_all_news_dates()
    return jsonify(dates)

@app.route('/news_by_date')
def news_by_date():
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({'error': 'Date parameter is required'}), 400
    
    articles = get_news_for_date(date_str)
    # Convert datetime objects to string for JSON serialization
    for article in articles:
        if 'date' in article and isinstance(article['date'], datetime):
            article['date'] = article['date'].strftime('%Y-%m-%d')
            
    return jsonify(articles=articles, date=date_str)

@app.route('/save_news', methods=['POST'])
def save_news():
    if 'user_id' not in session:
        return jsonify({'status': 'error', 'message': '로그인이 필요합니다'}), 401
    
    news_id = request.form.get('news_id')
    if not news_id:
        return jsonify({'status': 'error', 'message': '뉴스 ID가 필요합니다'}), 400
    
    user_id = session['user_id']
    if save_news_to_favorites(user_id, news_id):
        return jsonify({'status': 'success', 'message': '뉴스를 즐겨찾기에 추가했습니다'})
    else:
        return jsonify({'status': 'error', 'message': '즐겨찾기 추가에 실패했습니다'}), 500

if __name__ == "__main__":
    create_favorites_table() # Ensure the table exists
    app.run(debug=True)

