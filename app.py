from flask import Flask, render_template, request, redirect, url_for, flash, session, make_response
from models import db, Teacher, Rating
import os
from datetime import datetime, timedelta
import secrets
from werkzeug.utils import secure_filename
import json
import os
from dotenv import load_dotenv


app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # 2MB max file size

load_dotenv()

# Разрешенные расширения файлов
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}



# Время ограничения между оценками (в часах)
RATING_COOLDOWN_HOURS = 8

# Создаем папку для загрузок если её нет
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_photo(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Добавляем timestamp к имени файла чтобы избежать конфликтов
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{datetime.now().strftime('%Y%m%d%H%M%S')}{ext}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        return filename
    return None

def can_rate_teacher(teacher_id, request):
    """Проверяет, может ли пользователь оценить учителя"""
    last_rating_data = request.cookies.get('last_ratings')
    
    if not last_rating_data:
        return True, None
    
    try:
        ratings = json.loads(last_rating_data)
        last_rating_time = ratings.get(str(teacher_id))
        
        if last_rating_time:
            last_time = datetime.fromisoformat(last_rating_time)
            cooldown_end = last_time + timedelta(hours=RATING_COOLDOWN_HOURS)
            
            if datetime.now() < cooldown_end:
                time_left = cooldown_end - datetime.now()
                hours_left = int(time_left.total_seconds() // 3600)
                minutes_left = int((time_left.total_seconds() % 3600) // 60)
                return False, f"Вы можете оценить этого учителя again через {hours_left} часов {minutes_left} минут"
    
    except (json.JSONDecodeError, ValueError):
        pass
    
    return True, None

def update_rating_cookie(teacher_id, response):
    """Обновляет cookie с временем последней оценки"""
    last_rating_data = request.cookies.get('last_ratings', '{}')
    
    try:
        ratings = json.loads(last_rating_data)
    except json.JSONDecodeError:
        ratings = {}
    
    # Обновляем время для данного учителя
    ratings[str(teacher_id)] = datetime.now().isoformat()
    
    # Устанавливаем cookie на 30 дней
    response.set_cookie(
        'last_ratings', 
        json.dumps(ratings),
        max_age=30*24*3600,  # 30 дней
        httponly=True,
        secure=False  # True в production с HTTPS
    )
    
    return response

with app.app_context():
    db.create_all()
    # Добавляем тестовых учителей если база пустая
    if Teacher.query.count() == 0:
        teachers_data = [
            {'name': 'Иванова Мария Петровна', 'subject': 'Математика', 'photo': 'default_teacher.png', 'description': 'Опытный преподаватель математики с 15-летним стажем.'},
            {'name': 'Петров Алексей Владимирович', 'subject': 'Физика', 'photo': 'default_teacher.png', 'description': 'Специалист в области экспериментальной физики.'},
            {'name': 'Сидорова Елена Ивановна', 'subject': 'Литература', 'photo': 'default_teacher.png', 'description': 'Преподаватель русской и зарубежной литературы.'},
        ]
        for teacher_data in teachers_data:
            teacher = Teacher(**teacher_data)
            db.session.add(teacher)
        db.session.commit()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    teachers = Teacher.query.all()
    return render_template('index.html', teachers=teachers)

@app.route('/teacher/<int:teacher_id>', methods=['GET', 'POST'])
def teacher_detail(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    
    # Проверяем, может ли пользователь оценить этого учителя
    can_rate, message = can_rate_teacher(teacher_id, request)
    
    if request.method == 'POST':
        if not can_rate:
            flash(message, 'error')
            return redirect(url_for('teacher_detail', teacher_id=teacher.id))
            
        knowledge = int(request.form.get('knowledge', 0))
        communication = int(request.form.get('communication', 0))
        fairness = int(request.form.get('fairness', 0))
        preparation = int(request.form.get('preparation', 0))
        helpfulness = int(request.form.get('helpfulness', 0))
        comment = request.form.get('comment', '')
        
        if all(1 <= rating <= 5 for rating in [knowledge, communication, fairness, preparation, helpfulness]):
            rating = Rating(
                teacher_id=teacher.id,
                knowledge=knowledge,
                communication=communication,
                fairness=fairness,
                preparation=preparation,
                helpfulness=helpfulness,
                comment=comment
            )
            db.session.add(rating)
            db.session.commit()
            
            # Создаем response и обновляем cookie
            response = redirect(url_for('teacher_detail', teacher_id=teacher.id))
            response = update_rating_cookie(teacher_id, response)
            
            flash('Спасибо за вашу оценку!', 'success')
            return response
        else:
            flash('Пожалуйста, поставьте оценки от 1 до 5 по всем категориям.', 'error')
    
    ratings = Rating.query.filter_by(teacher_id=teacher.id).order_by(Rating.created_at.desc()).all()
    
    # Передаем информацию о возможности оценки в шаблон
    return render_template('teacher_detail.html', 
                         teacher=teacher, 
                         ratings=ratings,
                         can_rate=can_rate,
                         cooldown_message=message)

@app.route('/clear_ratings')
def clear_ratings():
    """Очищает cookie с оценками (для тестирования)"""
    response = redirect(url_for('index'))
    response.set_cookie('last_ratings', '', expires=0)
    flash('Ограничения оценок сброшены', 'success')
    return response

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if password == os.getenv('password'):
            session['admin_logged_in'] = True
            flash('Вы успешно вошли в админ-панель', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Неверный пароль', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Вы вышли из админ-панели', 'success')
    return redirect(url_for('index'))

@app.route('/admin')
@login_required
def admin_dashboard():
    teachers = Teacher.query.all()
    ratings = Rating.query.order_by(Rating.created_at.desc()).limit(10).all()
    total_teachers = Teacher.query.count()
    total_ratings = Rating.query.count()
    
    return render_template('admin.html', 
                         teachers=teachers, 
                         ratings=ratings,
                         total_teachers=total_teachers,
                         total_ratings=total_ratings)

@app.route('/admin/teacher/add', methods=['POST'])
@login_required
def add_teacher():
    name = request.form.get('name')
    subject = request.form.get('subject')
    description = request.form.get('description')
    photo_file = request.files.get('photo')
    
    if name and subject:
        # Обрабатываем загрузку фото
        photo_filename = 'default_teacher.png'  # фото по умолчанию
        if photo_file and photo_file.filename:
            saved_filename = save_photo(photo_file)
            if saved_filename:
                photo_filename = saved_filename
            else:
                flash('Недопустимый формат файла. Разрешены: png, jpg, jpeg, gif', 'error')
                return redirect(url_for('admin_dashboard'))
        
        teacher = Teacher(
            name=name, 
            subject=subject, 
            description=description, 
            photo=photo_filename
        )
        db.session.add(teacher)
        db.session.commit()
        flash('Учитель успешно добавлен', 'success')
    else:
        flash('Пожалуйста, заполните все обязательные поля', 'error')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/teacher/<int:teacher_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    
    if request.method == 'POST':
        teacher.name = request.form.get('name')
        teacher.subject = request.form.get('subject')
        teacher.description = request.form.get('description')
        
        photo_file = request.files.get('photo')
        if photo_file and photo_file.filename:
            saved_filename = save_photo(photo_file)
            if saved_filename:
                # Удаляем старое фото если оно не дефолтное
                if teacher.photo and teacher.photo != 'default_teacher.png':
                    old_photo_path = os.path.join(app.config['UPLOAD_FOLDER'], teacher.photo)
                    if os.path.exists(old_photo_path):
                        os.remove(old_photo_path)
                teacher.photo = saved_filename
            else:
                flash('Недопустимый формат файла. Разрешены: png, jpg, jpeg, gif', 'error')
                return redirect(url_for('edit_teacher', teacher_id=teacher_id))
        
        db.session.commit()
        flash('Информация о учителе обновлена', 'success')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('edit_teacher.html', teacher=teacher)

@app.route('/admin/teacher/<int:teacher_id>/delete')
@login_required
def delete_teacher(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    
    # Удаляем фото если оно не дефолтное
    if teacher.photo and teacher.photo != 'default_teacher.png':
        photo_path = os.path.join(app.config['UPLOAD_FOLDER'], teacher.photo)
        if os.path.exists(photo_path):
            os.remove(photo_path)
    
    # Удаляем все оценки этого учителя
    Rating.query.filter_by(teacher_id=teacher_id).delete()
    
    db.session.delete(teacher)
    db.session.commit()
    flash('Учитель и все его оценки удалены', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/rating/<int:rating_id>/delete')
@login_required
def delete_rating(rating_id):
    rating = Rating.query.get_or_404(rating_id)
    db.session.delete(rating)
    db.session.commit()
    flash('Оценка удалена', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
