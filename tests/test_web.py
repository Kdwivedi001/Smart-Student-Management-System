import re
import os
import pytest
from openpyxl import load_workbook
from io import BytesIO
pytest.importorskip('flask')
from app import create_app
from models import Base, database
from services import account, register

@pytest.fixture(params=["sqlite"] + (["mysql"] if os.getenv("TEST_MYSQL_URL") else []))
def app(tmp_path, request):
    url = os.environ["TEST_MYSQL_URL"] if request.param == "mysql" else f"sqlite:///{tmp_path}/test.db"
    if request.param == "mysql":
        engine, _ = database(url)
        if engine.url.database != "student_ci":
            engine.dispose()
            raise RuntimeError("MySQL tests require a disposable student_ci database")
        Base.metadata.drop_all(engine)
        engine.dispose()
    app=create_app(dict(TESTING=True,SECRET_KEY='x'*64,DATABASE_URL=url,SESSION_COOKIE_SECURE=False,ALLOW_REGISTRATION=True))
    Base.metadata.create_all(app.extensions['student_engine'])
    with app.extensions['student_sessions'].begin() as db:
        account(db,'admin@example.test','Admin123!','admin')
        for i in (1,2):
            register(db,dict(name=f'Student {i}',roll=f'R{i}',course='BCA',semester=1,email=f's{i}@example.test',password='Student123!'))
    yield app
    if request.param == 'mysql':
        Base.metadata.drop_all(app.extensions['student_engine'])
    app.extensions['student_engine'].dispose()

def token(client,path='/login'):
    response=client.get(path,follow_redirects=True)
    assert response.status_code==200
    return re.search(rb'name="csrf" value="([^"]+)"',response.data)[1].decode()

def login(client,email,password):
    return client.post('/login',data=dict(email=email,password=password,csrf=token(client)),follow_redirects=True)

def test_admin_workflow(app):
    c=app.test_client(); assert b'Academic dashboard' in login(c,'admin@example.test','Admin123!').data
    csrf=token(c,'/students/1')
    assert c.post('/students/1/marks',data=dict(csrf=csrf,subject='Python',exam='Midterm',obtained=80,maximum=100)).status_code==302
    assert c.post('/students/1/attendance',data=dict(csrf=csrf,day='2020-01-01',status='Present')).status_code==302
    assert b'80.0%' in c.get('/students/1').data
    export=c.get('/reports/all.xlsx'); assert export.status_code==200
    assert load_workbook(BytesIO(export.data))['Summary'].max_row==3
    assert c.post('/students/1/delete',data={}).status_code==400
    assert c.post('/students/1/delete',data=dict(csrf=csrf)).status_code==302
    assert c.get('/students/1').status_code==404

def test_student_permissions(app):
    c=app.test_client(); assert b'Student 1' in login(c,'s1@example.test','Student123!').data
    csrf=token(c,'/students/1')
    assert c.get('/students/2').status_code==403
    assert c.get('/reports/2.xlsx').status_code==403
    assert c.get('/reports/all.xlsx').status_code==403
    assert c.post('/students/1/marks',data=dict(csrf=csrf)).status_code==403
    assert c.get('/reports/1.xlsx').status_code==200
    assert c.post('/logout',data=dict(csrf=csrf)).status_code==302
    assert c.get('/dashboard').status_code==302

def test_registration(app):
    c=app.test_client(); csrf=token(c,'/register')
    response=c.post('/register',data=dict(csrf=csrf,email='new@example.test',password='NewPass123!',name='New Student',course='BCA',semester=1,roll='R3',role='admin'),follow_redirects=True)
    assert b'Registration complete' in response.data
    assert b'New Student' in login(c,'new@example.test','NewPass123!').data
    assert c.get('/reports/all.xlsx').status_code==403


def test_health_audit_and_throttle(app):
    c = app.test_client()
    assert c.get('/healthz').json == {'status': 'ok'}
    csrf = token(c)
    for _ in range(5):
        assert c.post('/login', data=dict(csrf=csrf, email='bad@example.test', password='wrong')).status_code == 200
    assert c.post('/login', data=dict(csrf=csrf, email='bad@example.test', password='wrong')).status_code == 429
    assert login(c, 'admin@example.test', 'Admin123!').status_code == 200
    assert b'auth.login' in c.get('/audit').data
    c.post('/logout', data=dict(csrf=token(c, '/dashboard')))
    assert login(c, 's1@example.test', 'Student123!').status_code == 200
    assert c.get('/audit').status_code == 403


def test_closed_registration(app):
    app.config['ALLOW_REGISTRATION'] = False
    c = app.test_client()
    assert c.get('/register').status_code == 403
