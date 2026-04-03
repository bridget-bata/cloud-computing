import os
import logging
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')

# ── Database config (Railway auto-injects DATABASE_URL) ───────────
db_url = os.environ.get('DATABASE_URL', 'sqlite:///todos.db')
if db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ── Model ─────────────────────────────────────────────────────────
class Todo(db.Model):
    __tablename__ = 'todos'
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, nullable=True)
    completed   = db.Column(db.Boolean, default=False)
    priority    = db.Column(db.String(20), default='medium')   # low / medium / high
    category    = db.Column(db.String(100), default='General')
    due_date    = db.Column(db.Date, nullable=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at  = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'description': self.description,
            'completed': self.completed, 'priority': self.priority,
            'category': self.category,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_at': self.created_at.isoformat(),
        }

# ── Web Routes ────────────────────────────────────────────────────
@app.route('/')
def index():
    status   = request.args.get('status', 'all')
    priority = request.args.get('priority', 'all')
    q        = request.args.get('q', '').strip()

    query = Todo.query
    if status == 'active':    query = query.filter_by(completed=False)
    elif status == 'done':    query = query.filter_by(completed=True)
    if priority != 'all':     query = query.filter_by(priority=priority)
    if q:                     query = query.filter(Todo.title.ilike(f'%{q}%'))

    todos     = query.order_by(Todo.created_at.desc()).all()
    total     = Todo.query.count()
    active    = Todo.query.filter_by(completed=False).count()
    done      = Todo.query.filter_by(completed=True).count()
    cats      = [c[0] for c in db.session.query(Todo.category).distinct().all() if c[0]]
    now       = datetime.utcnow()
    return render_template('index.html', todos=todos, total=total, active=active,
                           done=done, cats=cats, status=status, priority=priority,
                           q=q, now=now)

@app.route('/new', methods=['GET', 'POST'])
def new_todo():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        if not title:
            flash('Title is required.', 'error')
            return render_template('form.html', todo=None, action='Add')
        due = None
        raw = request.form.get('due_date', '')
        if raw:
            try: due = datetime.strptime(raw, '%Y-%m-%d').date()
            except: pass
        t = Todo(title=title,
                 description=request.form.get('description','').strip(),
                 priority=request.form.get('priority','medium'),
                 category=request.form.get('category','General').strip() or 'General',
                 due_date=due)
        db.session.add(t); db.session.commit()
        logger.info(f'Created todo #{t.id}: {t.title}')
        flash(f'"{t.title}" added!', 'success')
        return redirect(url_for('index'))
    return render_template('form.html', todo=None, action='Add')

@app.route('/edit/<int:tid>', methods=['GET', 'POST'])
def edit_todo(tid):
    t = Todo.query.get_or_404(tid)
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        if not title:
            flash('Title is required.', 'error')
            return render_template('form.html', todo=t, action='Save')
        due = None
        raw = request.form.get('due_date', '')
        if raw:
            try: due = datetime.strptime(raw, '%Y-%m-%d').date()
            except: pass
        t.title       = title
        t.description = request.form.get('description','').strip()
        t.priority    = request.form.get('priority', t.priority)
        t.category    = request.form.get('category', t.category).strip() or 'General'
        t.due_date    = due
        t.updated_at  = datetime.utcnow()
        db.session.commit()
        logger.info(f'Updated todo #{tid}')
        flash(f'"{t.title}" updated!', 'success')
        return redirect(url_for('index'))
    return render_template('form.html', todo=t, action='Save')

@app.route('/toggle/<int:tid>', methods=['POST'])
def toggle(tid):
    t = Todo.query.get_or_404(tid)
    t.completed = not t.completed
    t.updated_at = datetime.utcnow()
    db.session.commit()
    logger.info(f'Toggled todo #{tid} → {"done" if t.completed else "active"}')
    return redirect(url_for('index',
        status=request.form.get('status','all'),
        priority=request.form.get('priority','all'),
        q=request.form.get('q','')))

@app.route('/delete/<int:tid>', methods=['POST'])
def delete_todo(tid):
    t = Todo.query.get_or_404(tid)
    name = t.title
    db.session.delete(t); db.session.commit()
    logger.info(f'Deleted todo #{tid}: {name}')
    flash(f'"{name}" deleted.', 'warning')
    return redirect(url_for('index',
        status=request.form.get('status','all'),
        priority=request.form.get('priority','all'),
        q=request.form.get('q','')))

# ── JSON API ──────────────────────────────────────────────────────
@app.route('/api/todos')
def api_list():
    return jsonify([t.to_dict() for t in Todo.query.order_by(Todo.created_at.desc()).all()])

@app.route('/api/todos', methods=['POST'])
def api_create():
    d = request.get_json()
    if not d or not d.get('title'):
        return jsonify({'error': 'title required'}), 400
    t = Todo(title=d['title'], description=d.get('description',''),
             priority=d.get('priority','medium'), category=d.get('category','General'))
    db.session.add(t); db.session.commit()
    return jsonify(t.to_dict()), 201

@app.route('/api/todos/<int:tid>', methods=['GET'])
def api_get(tid):
    return jsonify(Todo.query.get_or_404(tid).to_dict())

@app.route('/api/todos/<int:tid>', methods=['PUT'])
def api_update(tid):
    t = Todo.query.get_or_404(tid)
    d = request.get_json()
    for f in ('title','description','completed','priority','category'):
        if f in d: setattr(t, f, d[f])
    t.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(t.to_dict())

@app.route('/api/todos/<int:tid>', methods=['DELETE'])
def api_delete(tid):
    t = Todo.query.get_or_404(tid)
    db.session.delete(t); db.session.commit()
    return jsonify({'message': f'Todo {tid} deleted'})

@app.route('/health')
def health():
    try:
        db.session.execute(db.text('SELECT 1'))
        db_ok = 'ok'
    except Exception as e:
        logger.error(e); db_ok = 'error'
    return jsonify({'status': 'ok', 'database': db_ok,
                    'timestamp': datetime.utcnow().isoformat()})

# ── Startup ───────────────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        logger.info('DB ready.')
    port  = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)