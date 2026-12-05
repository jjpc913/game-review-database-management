"""GAME_SERVICE web GUI. Run: python3 app/app.py  → http://localhost:8000"""
import datetime as dt
import os
from urllib.parse import urlparse
import mysql.connector
from flask import Flask, g, render_template, request, redirect, session, flash, abort

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(line.strip().split('=', 1) for line in open(os.path.join(HERE, '.env'))
           if '=' in line and not line.lstrip().startswith('#'))

app = Flask(__name__)
app.secret_key = ENV.get('SECRET_KEY', 'dev')  # only signs the "logged in as" cookie


def db():
    if 'db' not in g:
        g.db = mysql.connector.connect(host=ENV.get('DB_HOST', 'localhost'), port=int(ENV.get('DB_PORT', 3306)),
                                       user=ENV['DB_USER'], password=ENV.get('DB_PASSWORD', ''),
                                       database=ENV.get('DB_NAME', 'GAME_SERVICE'),
                                       unix_socket=ENV.get('DB_SOCKET') or None)
    return g.db


@app.teardown_appcontext
def close_db(_):
    if 'db' in g:
        g.db.close()


def q(sql, args=(), one=False):
    cur = db().cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows


def write(sql, args=(), ok=None):
    """Run one INSERT/UPDATE/DELETE; show the DB error to the user instead of crashing."""
    try:
        cur = db().cursor()
        cur.execute(sql, args)
        db().commit()
        if ok:
            flash(ok)
        return cur.lastrowid
    except mysql.connector.Error as e:
        db().rollback()
        flash(f'Database error: {e.msg}')


def back(default='/'):
    return redirect(request.form.get('next') or request.referrer or default)


@app.before_request
def load_me():
    g.me = None
    if 'uid' in session:
        g.me = q('SELECT user_id, username FROM USER WHERE user_id = %s', (session['uid'],), one=True)
        if not g.me:
            session.pop('uid')
    if request.method == 'POST' and request.endpoint not in ('login', 'signup') and not g.me:
        flash('Pick a user first.')
        return back()


@app.context_processor
def all_users():
    return {'users': q('SELECT user_id, username FROM USER ORDER BY username')}


@app.template_filter('stars')
def stars(n):
    n = round(float(n or 0))
    return '★' * n + '☆' * (5 - n)


@app.template_filter('nicedate')
def nicedate(d):
    return f'{d:%b} {d.day}, {d.year}' if d else 'unknown'  # no %-d: it fails on Windows


# ---------- login ----------
@app.post('/login')
def login():
    old, session['uid'] = session.get('uid'), int(request.form['user_id'])
    # switching while on your own profile takes you to the new user's own profile
    if old and urlparse(request.referrer or '').path == f'/user/{old}':
        return redirect(f'/user/{session["uid"]}')
    return back()


# ---------- feed ----------
@app.get('/')
def feed():
    items = q('SELECT * FROM feed_v WHERE follower_id = %s ORDER BY review_date DESC, review_id DESC',
              (g.me['user_id'],)) if g.me else []
    following = q('SELECT u.user_id, u.username FROM FOLLOWS f JOIN USER u ON u.user_id = f.user_id_2 '
                  'WHERE f.user_id_1 = %s ORDER BY u.username', (g.me['user_id'],)) if g.me else []
    unreviewed = q('SELECT game_id, title FROM GAME WHERE game_id NOT IN '
                   '(SELECT game_id FROM REVIEW WHERE user_id = %s) ORDER BY title', (g.me['user_id'],)) if g.me else []
    return render_template('feed.html', items=items, following=following, unreviewed=unreviewed)


# ---------- games ----------
@app.get('/games')
def games():
    a = request.args
    where, args = ['v.title LIKE %s'], ['%' + a.get('q', '') + '%']
    if a.get('genre'):
        where.append('v.game_id IN (SELECT game_id FROM BELONGS_TO WHERE genre_id = %s)')
        args.append(a['genre'])
    if a.get('platform'):
        where.append('v.game_id IN (SELECT game_id FROM AVAILABLE_ON WHERE platform_id = %s)')
        args.append(a['platform'])
    rows = q('SELECT v.*, (SELECT GROUP_CONCAT(ge.name ORDER BY ge.name SEPARATOR \', \') FROM BELONGS_TO b '
             'JOIN GENRE ge ON ge.genre_id = b.genre_id WHERE b.game_id = v.game_id) AS genres '
             f'FROM game_rating_v v WHERE {" AND ".join(where)} ORDER BY v.title', args)
    return render_template('games.html', games=rows,
                           genres=q('SELECT * FROM GENRE ORDER BY name'),
                           platforms=q('SELECT * FROM PLATFORM ORDER BY name'),
                           titles=q('SELECT title FROM GAME ORDER BY title'))


@app.get('/game/<int:gid>')
def game(gid):
    gm = q('SELECT * FROM game_rating_v WHERE game_id = %s', (gid,), one=True) or abort(404)
    me = g.me['user_id'] if g.me else None
    return render_template(
        'game.html', game=gm,
        genres=q('SELECT ge.name FROM GENRE ge JOIN BELONGS_TO b ON b.genre_id = ge.genre_id '
                 'WHERE b.game_id = %s ORDER BY ge.name', (gid,)),
        platforms=q('SELECT p.name FROM PLATFORM p JOIN AVAILABLE_ON a ON a.platform_id = p.platform_id '
                    'WHERE a.game_id = %s ORDER BY p.name', (gid,)),
        reviews=q('SELECT r.*, u.username FROM REVIEW r JOIN USER u ON u.user_id = r.user_id '
                  'WHERE r.game_id = %s ORDER BY r.review_date DESC, r.review_id DESC', (gid,)),
        mine=q('SELECT * FROM REVIEW WHERE game_id = %s AND user_id = %s', (gid, me), one=True),
        achievements=q('SELECT a.*, un.user_id IS NOT NULL AS unlocked FROM ACHIEVEMENT a '
                       'LEFT JOIN UNLOCKS un ON un.achievement_id = a.achievement_id AND un.user_id = %s '
                       'WHERE a.game_id = %s ORDER BY a.achievement_id', (me, gid)))


# ---------- reviews ----------
@app.post('/review')  # from the feed: game picked in the form
@app.post('/game/<int:gid>/review')
def add_review(gid=None):
    if gid is None:  # feed form sends the title typed into the search box
        row = q('SELECT game_id FROM GAME WHERE title = %s', (request.form['title'].strip(),), one=True)
        if not row:
            flash('No game with that exact title. Pick one from the list as you type.')
            return back()
        gid = row['game_id']
    write('INSERT INTO REVIEW (rating, review_date, review_text, user_id, game_id) VALUES (%s, %s, %s, %s, %s)',
          (request.form['rating'], dt.date.today(), request.form['text'].strip() or None, g.me['user_id'], gid),
          'Review posted.')
    return back()


@app.post('/review/<int:rid>/edit')
def edit_review(rid):
    write('UPDATE REVIEW SET rating = %s, review_text = %s, review_date = %s WHERE review_id = %s AND user_id = %s',
          (request.form['rating'], request.form['text'].strip() or None, dt.date.today(), rid, g.me['user_id']),
          'Review updated.')
    return back()


@app.post('/review/<int:rid>/delete')
def delete_review(rid):
    write('DELETE FROM REVIEW WHERE review_id = %s AND user_id = %s', (rid, g.me['user_id']), 'Review deleted.')
    return back()


# ---------- achievements ----------
@app.post('/achievement/<int:aid>/unlock')
def unlock(aid):
    write('INSERT INTO UNLOCKS (user_id, achievement_id) VALUES (%s, %s)', (g.me['user_id'], aid),
          'Achievement unlocked.')
    return back()


@app.post('/achievement/<int:aid>/relock')
def relock(aid):
    write('DELETE FROM UNLOCKS WHERE user_id = %s AND achievement_id = %s', (g.me['user_id'], aid),
          'Achievement re-locked.')
    return back()


# ---------- users ----------
@app.get('/user/<int:uid>')
def profile(uid):
    u = q('SELECT * FROM user_stats_v WHERE user_id = %s', (uid,), one=True) or abort(404)
    me = g.me['user_id'] if g.me else None
    return render_template(
        'profile.html', u=u, is_me=(uid == me),
        following_them=bool(q('SELECT 1 FROM FOLLOWS WHERE user_id_1 = %s AND user_id_2 = %s', (me, uid))),
        reviews=q('SELECT r.*, g.title FROM REVIEW r JOIN GAME g ON g.game_id = r.game_id '
                  'WHERE r.user_id = %s ORDER BY r.review_date DESC, r.review_id DESC', (uid,)),
        followers=q('SELECT u.user_id, u.username FROM FOLLOWS f JOIN USER u ON u.user_id = f.user_id_1 '
                    'WHERE f.user_id_2 = %s ORDER BY u.username', (uid,)),
        following=q('SELECT u.user_id, u.username FROM FOLLOWS f JOIN USER u ON u.user_id = f.user_id_2 '
                    'WHERE f.user_id_1 = %s ORDER BY u.username', (uid,)),
        unlocks=q('SELECT a.achievement_id, a.name, g.game_id, g.title FROM UNLOCKS un '
                  'JOIN ACHIEVEMENT a ON a.achievement_id = un.achievement_id '
                  'JOIN GAME g ON g.game_id = a.game_id WHERE un.user_id = %s ORDER BY g.title, a.name', (uid,)))


@app.post('/user/<int:uid>/follow')
def follow(uid):
    write('INSERT INTO FOLLOWS (user_id_1, user_id_2) VALUES (%s, %s)', (g.me['user_id'], uid), 'Followed.')
    return back()


@app.post('/user/<int:uid>/unfollow')
def unfollow(uid):
    write('DELETE FROM FOLLOWS WHERE user_id_1 = %s AND user_id_2 = %s', (g.me['user_id'], uid), 'Unfollowed.')
    return back()


@app.post('/me/email')
def change_email():
    write('UPDATE USER SET email = %s WHERE user_id = %s', (request.form['email'].strip(), g.me['user_id']),
          'Email updated.')
    return back()


@app.post('/me/delete')
def delete_me():
    # cascades to REVIEW, FOLLOWS, UNLOCKS; load_me() drops the session once the user is gone
    write('DELETE FROM USER WHERE user_id = %s', (g.me['user_id'],), f'Deleted user {g.me["username"]}.')
    return redirect('/')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        uid = write('INSERT INTO USER (username, email, join_date) VALUES (%s, %s, %s)',
                    (request.form['username'].strip(), request.form['email'].strip(), dt.date.today()),
                    'Account created. You are now logged in.')
        if uid:
            session['uid'] = uid
            return redirect(f'/user/{uid}')
    return render_template('signup.html')


# ---------- stats ----------
STATS = [  # (title, one-line description, SQL); column aliases are the table headers
    ('Top rated games', 'The 10 best-rated games that have at least one review. Uses the view game_rating_v.',
     'SELECT title AS Game, num_reviews AS Reviews, avg_rating AS `Avg rating` FROM game_rating_v '
     'WHERE num_reviews > 0 ORDER BY avg_rating DESC, num_reviews DESC, title LIMIT 10'),
    ('User activity', 'How active each user is. Uses the view user_stats_v.',
     'SELECT username AS User, num_reviews AS Reviews, num_followers AS Followers, '
     'num_following AS Following, num_unlocks AS Achievements FROM user_stats_v ORDER BY num_reviews DESC, username'),
    ('Users with more achievements than average', 'Nested subquery with GROUP BY and HAVING.',
     'SELECT u.username AS User, COUNT(un.achievement_id) AS Achievements FROM USER u '
     'JOIN UNLOCKS un ON u.user_id = un.user_id GROUP BY u.username '
     'HAVING COUNT(un.achievement_id) > (SELECT AVG(user_total) FROM '
     '(SELECT COUNT(*) AS user_total FROM UNLOCKS GROUP BY user_id) AS totals) ORDER BY Achievements DESC'),
    ('Highest rated genres', 'Average review rating per genre, joining GENRE, BELONGS_TO and REVIEW.',
     'SELECT ge.name AS Genre, COUNT(r.review_id) AS Reviews, ROUND(AVG(r.rating), 2) AS `Avg rating` '
     'FROM GENRE ge JOIN BELONGS_TO b ON ge.genre_id = b.genre_id JOIN REVIEW r ON b.game_id = r.game_id '
     'GROUP BY ge.name ORDER BY `Avg rating` DESC'),
    ('Games per platform', 'LEFT JOIN, so platforms with no games still show up.',
     'SELECT p.name AS Platform, COUNT(ao.game_id) AS Games FROM PLATFORM p '
     'LEFT JOIN AVAILABLE_ON ao ON p.platform_id = ao.platform_id '
     'GROUP BY p.platform_id, p.name ORDER BY Games DESC, p.name'),
]


@app.get('/stats')
def stats():
    return render_template('stats.html', tables=[(t, d, q(sql)) for t, d, sql in STATS])


if __name__ == '__main__':
    app.run(port=8000, debug=True)
