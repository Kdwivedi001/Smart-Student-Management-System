from datetime import date, timedelta
from io import BytesIO
import pytest
from sqlalchemy import select, func
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable
from openpyxl import load_workbook
from models import Base, database, User, Student, Attendance, Mark
from services import account, register, verify_password, save_mark, save_attendance, summaries, update_student
from analytics import insights
from reports import make_report
from seed import seed

@pytest.fixture
def db():
    engine, factory = database('sqlite://')
    Base.metadata.create_all(engine)
    with factory() as session:
        yield session
    engine.dispose()

def person(db):
    return register(db,dict(name='Test Student',roll='R1',course='BCA',semester=1,email='test@example.test',password='Secret123!'))

def test_password_and_validation(db):
    s=person(db); u=db.get(User,s.user_id)
    assert u.password_hash!='Secret123!'
    assert verify_password('Secret123!',u.password_hash)
    assert not verify_password('wrong',u.password_hash)
    with pytest.raises(ValueError): person(db)
    with pytest.raises(ValueError): account(db,'not-email','12345678')
    update_student(db,s,dict(name='Updated',roll='R1',course='BCA',semester=2))
    assert s.semester==2

def test_aggregation_updates_and_constraints(db):
    s=person(db)
    assert summaries(db)[0]['result']=='Pending'
    today=date.today().isoformat(); yesterday=(date.today()-timedelta(days=1)).isoformat()
    save_attendance(db,s.id,dict(day=today,status='Absent'))
    save_attendance(db,s.id,dict(day=today,status='Present'))
    save_attendance(db,s.id,dict(day=yesterday,status='Absent'))
    save_mark(db,s.id,dict(subject='SQL',exam='Mid',obtained=45,maximum=50))
    save_mark(db,s.id,dict(subject='SQL',exam='Mid',obtained=40,maximum=50))
    save_mark(db,s.id,dict(subject='Python',exam='Mid',obtained=60,maximum=100))
    r=summaries(db)[0]
    assert (r['total'],r['present'],r['attendance'])==(2,1,50)
    assert (r['obtained'],r['maximum'],r['score'],r['grade'])==(100,150,66.67,'C')
    with pytest.raises(ValueError): save_mark(db,s.id,dict(subject='SQL',exam='Final',obtained=101,maximum=100))
    with pytest.raises(ValueError): save_attendance(db,s.id,dict(day=(date.today()+timedelta(days=1)).isoformat(),status='Present'))
    assert insights([r])[s.id]['needs_support']
    assert insights([r])[s.id]['anomaly']=='Not enough comparable data'

def test_cascade(db):
    s=person(db); save_mark(db,s.id,dict(subject='SQL',exam='Mid',obtained=45,maximum=50)); db.commit()
    db.delete(db.get(User,s.user_id)); db.commit()
    assert db.scalar(select(func.count()).select_from(Student))==0
    assert db.scalar(select(func.count()).select_from(Mark))==0

def test_demo_ml_excel(db):
    assert seed(db)==12; assert seed(db)==0
    rows=summaries(db); advice=insights(rows)
    assert len(rows)==12
    assert all(x['anomaly']!='Not enough comparable data' for x in advice.values())
    assert any(x['needs_support'] for x in advice.values())
    rows[0]['name']='=1+1'
    wb=load_workbook(make_report(rows,advice,[('DEMO001',date.today(),'Present')],[('DEMO001','SQL','Midterm',80,100)]))
    assert wb.sheetnames==['Summary','Attendance','Marks']
    assert wb['Summary'].max_row==13
    assert wb['Summary']['B2'].data_type=='s'
    assert wb['Summary']['B2'].value=="'=1+1"
    assert wb['Attendance'].max_row==2

def test_mysql_schema_compiles():
    for table in Base.metadata.sorted_tables:
        assert 'CREATE TABLE' in str(CreateTable(table).compile(dialect=mysql.dialect()))


def test_login_throttling_and_audit(db):
    from datetime import datetime
    from security import audit, fingerprint, login_allowed, record_failure
    from models import AuditEvent, LoginAttempt
    now = datetime(2025, 1, 1, 12)
    ip = fingerprint('local-test-secret', '127.0.0.1')
    key = fingerprint('local-test-secret', 'test@example.test')
    assert login_allowed(db, ip, key, now)
    for _ in range(5):
        record_failure(db, ip, key, now)
    assert not login_allowed(db, ip, key, now)
    assert login_allowed(db, ip, key, now + timedelta(minutes=16))
    audit(db, 'marks.save', 1, 2)
    db.commit()
    assert db.scalar(select(AuditEvent)).action == 'marks.save'
    assert db.scalar(select(func.count()).select_from(LoginAttempt)) == 5
