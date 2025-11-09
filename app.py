from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, Teacher, Rating
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Создаем папку для загрузок если её нет
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

with app.app_context():
    db.create_all()
    # Добавляем тестовых учителей если база пустая
    if Teacher.query.count() == 0:
        teachers_data = [
            {'name': 'Иванова Мария Петровна', 'subject': 'Математика', 'photo': 'default1.jpg'},
            {'name': 'Петров Алексей Владимирович', 'subject': 'Физика', 'photo': 'default2.jpg'},
            {'name': 'Сидорова Елена Ивановна', 'subject': 'Литература', 'photo': 'default3.jpg'},
        ]
        for teacher_data in teachers_data:
            teacher = Teacher(**teacher_data)
            db.session.add(teacher)
        db.session.commit()

@app.route('/')
def index():
    teachers = Teacher.query.all()
    return render_template('index.html', teachers=teachers)

@app.route('/teacher/<int:teacher_id>', methods=['GET', 'POST'])
def teacher_detail(teacher_id):
    teacher = Teacher.query.get_or_404(teacher_id)
    
    if request.method == 'POST':
        knowledge = int(request.form.get('knowledge', 0))
        communication = int(request.form.get('communication', 0))
        fairness = int(request.form.get('fairness', 0))
        preparation = int(request.form.get('preparation', 0))
        helpfulness = int(request.form.get('helpfulness', 0))
        comment = request.form.get('comment', '')
        
        # Проверяем что все оценки в диапазоне 1-5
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
            flash('Спасибо за вашу оценку!', 'success')
            return redirect(url_for('teacher_detail', teacher_id=teacher.id))
        else:
            flash('Пожалуйста, поставьте оценки от 1 до 5 по всем категориям.', 'error')
    
    ratings = Rating.query.filter_by(teacher_id=teacher.id).order_by(Rating.created_at.desc()).all()
    return render_template('teacher_detail.html', teacher=teacher, ratings=ratings)

if __name__ == '__main__':
    app.run(debug=True)
