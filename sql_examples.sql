USE student_system;
-- 1. List students and their email addresses (admin-only data).
SELECT s.roll, s.name, s.course, s.semester, u.email
FROM students s JOIN users u ON s.user_id = u.id ORDER BY s.roll;
-- 2. Attendance percentage per student, including students without entries.
SELECT s.roll, s.name, COUNT(a.id) AS recorded_days,
       SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present_days,
       ROUND(100.0 * SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) / NULLIF(COUNT(a.id),0),2) AS attendance_pct
FROM students s LEFT JOIN attendance a ON s.id=a.student_id GROUP BY s.id,s.roll,s.name;
-- 3. Weighted assessment marks.
SELECT s.roll,s.name,ROUND(100.0*SUM(m.obtained)/NULLIF(SUM(m.maximum),0),2) AS score_pct
FROM students s LEFT JOIN marks m ON s.id=m.student_id GROUP BY s.id,s.roll,s.name;
-- 4. Students with recorded aggregate below 60 percent.
SELECT s.roll,s.name,ROUND(100.0*SUM(m.obtained)/SUM(m.maximum),2) AS score_pct
FROM students s JOIN marks m ON s.id=m.student_id GROUP BY s.id,s.roll,s.name
HAVING 100.0*SUM(m.obtained)/SUM(m.maximum)<60 ORDER BY score_pct;
-- 5. Assessment averages by subject and exam.
SELECT subject,exam,ROUND(AVG(100.0*obtained/maximum),2) AS mean_pct, COUNT(*) AS records
FROM marks GROUP BY subject,exam ORDER BY subject,exam;
