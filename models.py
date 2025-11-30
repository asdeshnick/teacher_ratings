from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Teacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    photo = db.Column(db.String(200), default='default_teacher.png')
    description = db.Column(db.Text, nullable=True)
    
    def average_rating(self):
        ratings = Rating.query.filter_by(teacher_id=self.id).all()
        if ratings:
            total = sum(rating.average_rating() for rating in ratings)
            return round(total / len(ratings), 1)
        return 0

class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teacher.id'), nullable=False)
    knowledge = db.Column(db.Integer, nullable=False)
    communication = db.Column(db.Integer, nullable=False)
    fairness = db.Column(db.Integer, nullable=False)
    preparation = db.Column(db.Integer, nullable=False)
    helpfulness = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    teacher = db.relationship('Teacher', backref=db.backref('ratings', lazy=True))
    
    def average_rating(self):
        ratings = [self.knowledge, self.communication, self.fairness, self.preparation, self.helpfulness]
        return round(sum(ratings) / len(ratings), 1)
