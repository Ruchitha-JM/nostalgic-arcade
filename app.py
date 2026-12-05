import os
import re
from datetime import datetime, timezone
from flask import Flask, jsonify, request, render_template, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-only-change-this-secret-before-deploying')
database_url = os.environ.get('DATABASE_URL', 'sqlite:///nostalgic_arcade.db')
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql+psycopg://', 1)
elif database_url.startswith('postgresql://'):
    database_url = database_url.replace('postgresql://', 'postgresql+psycopg://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('COOKIE_SECURE', '0') == '1'
app.config['PERMANENT_SESSION_LIFETIME'] = 60 * 60 * 24 * 30

db = SQLAlchemy(app)

class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

class Favourite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id', ondelete='CASCADE'), nullable=False, index=True)
    game_id = db.Column(db.String(40), nullable=False)
    __table_args__ = (db.UniqueConstraint('player_id', 'game_id', name='uq_player_game_favourite'),)

class GameScore(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id', ondelete='CASCADE'), nullable=False, index=True)
    game_id = db.Column(db.String(40), nullable=False, index=True)
    points = db.Column(db.Integer, nullable=False)
    meta = db.Column(db.String(120), nullable=False, default='score')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

class GameProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id', ondelete='CASCADE'), nullable=False, index=True)
    game_id = db.Column(db.String(40), nullable=False)
    best_score = db.Column(db.Integer, nullable=False, default=0)
    games_played = db.Column(db.Integer, nullable=False, default=0)
    total_seconds = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    __table_args__ = (db.UniqueConstraint('player_id', 'game_id', name='uq_player_game_progress'),)

VALID_GAMES = {'snake','pong','pacman','2048','memory','racer','breakout','tictac','whack','dino','mines','dave','dontblink','wrongway','potato','oddone'}

def current_player():
    player_id = session.get('player_id')
    return db.session.get(Player, player_id) if player_id else None

def auth_required():
    player = current_player()
    if not player:
        return None, (jsonify({'error': 'Please sign in to continue.'}), 401)
    return player, None

@app.get('/')
def home():
    return render_template('index.html')

@app.get('/health')
def health():
    return jsonify({'status': 'ok'})

@app.post('/api/auth/signup')
def signup():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not re.fullmatch(r"[A-Za-z0-9 _.-]{2,32}", name):
        return jsonify({'error': 'Player name must be 2–32 characters and use letters, numbers, spaces, . _ or -.'}), 400
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({'error': 'Enter a valid email address.'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password must contain at least 8 characters.'}), 400
    if Player.query.filter_by(email=email).first():
        return jsonify({'error': 'An account with this email already exists. Sign in instead.'}), 409
    player = Player(name=name, email=email, password_hash=generate_password_hash(password))
    db.session.add(player)
    db.session.commit()
    session.clear()
    session['player_id'] = player.id
    session.permanent = True
    return jsonify({'player': {'name': player.name, 'email': player.email}, 'created': True})

@app.post('/api/auth/login')
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    player = Player.query.filter_by(email=email).first()
    if not player or not check_password_hash(player.password_hash, password):
        return jsonify({'error': 'Email or password is incorrect.'}), 401
    session.clear()
    session['player_id'] = player.id
    session.permanent = True
    return jsonify({'player': {'name': player.name, 'email': player.email}, 'created': False})

@app.post('/api/auth/logout')
def logout():
    session.clear()
    return jsonify({'ok': True})

@app.get('/api/me')
def me():
    player = current_player()
    if not player:
        return jsonify({'player': None})
    return jsonify({'player': {'name': player.name, 'email': player.email}})

@app.get('/api/state')
def state():
    player, error = auth_required()
    if error: return error
    favourites = [f.game_id for f in Favourite.query.filter_by(player_id=player.id).all()]
    return jsonify({'favourites': favourites})

@app.post('/api/favourites/<game_id>')
def toggle_favourite(game_id):
    player, error = auth_required()
    if error: return error
    if game_id not in VALID_GAMES: return jsonify({'error': 'Unknown game.'}), 404
    fav = Favourite.query.filter_by(player_id=player.id, game_id=game_id).first()
    if fav:
        db.session.delete(fav); saved = False
    else:
        db.session.add(Favourite(player_id=player.id, game_id=game_id)); saved = True
    db.session.commit()
    return jsonify({'saved': saved})

@app.post('/api/scores')
def add_score():
    player, error = auth_required()
    if error: return error
    data = request.get_json(silent=True) or {}
    game_id = str(data.get('game', ''))
    if game_id not in VALID_GAMES: return jsonify({'error': 'Unknown game.'}), 400
    try: points = int(data.get('points', 0))
    except (TypeError, ValueError): return jsonify({'error': 'Invalid score.'}), 400
    points = max(0, min(points, 100000))
    meta = str(data.get('meta', 'score'))[:120]
    try: duration = max(0, min(int(data.get('duration_seconds', 0)), 86400))
    except (TypeError, ValueError): duration = 0
    row = GameScore(player_id=player.id, game_id=game_id, points=points, meta=meta)
    progress = GameProgress.query.filter_by(player_id=player.id, game_id=game_id).first()
    if not progress:
        progress = GameProgress(player_id=player.id, game_id=game_id)
        db.session.add(progress)
    progress.best_score = max(progress.best_score, points)
    progress.games_played += 1
    progress.total_seconds += duration
    db.session.add(row); db.session.commit()
    return jsonify({'ok': True, 'score_id': row.id, 'progress': {'best_score': progress.best_score, 'games_played': progress.games_played, 'total_seconds': progress.total_seconds}})

@app.get('/api/progress')
def progress():
    player, error = auth_required()
    if error: return error
    rows = GameProgress.query.filter_by(player_id=player.id).all()
    return jsonify({'progress': [{'game': r.game_id, 'best_score': r.best_score, 'games_played': r.games_played, 'total_seconds': r.total_seconds} for r in rows]})

@app.get('/api/leaderboard')
def leaderboard():
    overall = db.session.query(Player.id, Player.name, func.coalesce(func.sum(GameScore.points), 0).label('points')).join(GameScore, Player.id == GameScore.player_id).group_by(Player.id, Player.name).order_by(func.sum(GameScore.points).desc(), Player.name.asc()).limit(100).all()
    per_game = db.session.query(Player.name, GameScore.game_id, func.max(GameScore.points).label('best'), func.max(GameScore.meta).label('meta')).join(GameScore, Player.id == GameScore.player_id).group_by(Player.id, Player.name, GameScore.game_id).order_by(GameScore.game_id.asc(), func.max(GameScore.points).desc()).all()
    games = {}
    for name, game_id, best, meta in per_game:
        games.setdefault(game_id, []).append({'name': name, 'points': int(best), 'meta': meta})
    return jsonify({'overall': [{'name': r.name, 'points': int(r.points)} for r in overall], 'games': games})

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=os.environ.get('FLASK_DEBUG') == '1')
