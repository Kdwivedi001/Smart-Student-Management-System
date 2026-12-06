-- Run as MySQL administrator, locally. Replace the password before execution.
CREATE DATABASE IF NOT EXISTS student_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'student_app'@'localhost' IDENTIFIED BY 'REPLACE_WITH_RANDOM_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, REFERENCES ON student_system.* TO 'student_app'@'localhost';
-- Run flask --app app init-db to create the four application tables.
