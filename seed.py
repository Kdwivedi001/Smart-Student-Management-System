"""Fictional records. Never seed a production database."""
from datetime import date, timedelta
from sqlalchemy import select
from models import User
from services import register, save_attendance, save_mark


def seed(db):
    names = ['Aarav Sharma','Diya Verma','Kabir Singh','Meera Patel','Rohan Gupta','Isha Das','Neel Joshi','Ananya Rao','Arjun Nair','Tara Sen','Vivaan Shah','Sana Khan']
    count = 0
    for i, name in enumerate(names):
        email = f'demo{i+1}@example.test'
        if db.scalar(select(User).where(User.email==email)):
            continue
        s = register(db, dict(email=email,password='DemoOnly123!',name=name,roll=f'DEMO{i+1:03}',course='BCA',semester=3))
        present = [19,18,16,20,14,17,18,19,12,16,8,20][i]
        score = [92,78,65,88,55,74,84,81,48,69,35,96][i]
        for d in range(20):
            save_attendance(db,s.id,dict(day=(date.today()-timedelta(days=d+1)).isoformat(),status='Present' if d<present else 'Absent'))
        for j, subject in enumerate(['Python','SQL','Web Development','Computer Networks']):
            save_mark(db,s.id,dict(subject=subject,exam='Midterm',maximum=100,obtained=min(100,max(0,score+j*2-3))))
        count += 1
    return count
