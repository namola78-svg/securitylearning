-- New reconstruction of the source's displayed table contract; not original bytes.
PRAGMA foreign_keys=ON;
CREATE TABLE courses(id TEXT NOT NULL PRIMARY KEY,title TEXT NOT NULL);
CREATE TABLE enrollments(
 id TEXT NOT NULL PRIMARY KEY,
 course_id TEXT NOT NULL REFERENCES courses(id),
 status TEXT NOT NULL CHECK(status IN ('ACTIVE','CANCELLED')),
 reviewer TEXT
);
