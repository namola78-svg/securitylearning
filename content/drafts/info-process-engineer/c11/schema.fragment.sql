PRAGMA foreign_keys = ON;
CREATE TABLE member (
  member_id TEXT NOT NULL PRIMARY KEY,
  member_name TEXT NOT NULL
);
CREATE TABLE course (
  course_id TEXT NOT NULL PRIMARY KEY,
  course_title TEXT NOT NULL
);
CREATE TABLE offering (
  offering_id TEXT NOT NULL PRIMARY KEY,
  course_id TEXT NOT NULL REFERENCES course(course_id)
);
CREATE TABLE enrollment (
  member_id TEXT NOT NULL REFERENCES member(member_id),
  offering_id TEXT NOT NULL REFERENCES offering(offering_id),
  status TEXT NOT NULL CHECK(status IN ('신청','대기','수강','취소')),
  PRIMARY KEY(member_id, offering_id)
);
-- 부모 표부터 데이터 입력 후 재결합한다.
SELECT m.member_id, m.member_name, o.offering_id,
       c.course_id, c.course_title, e.status
FROM enrollment AS e
JOIN member AS m ON m.member_id = e.member_id
JOIN offering AS o ON o.offering_id = e.offering_id
JOIN course AS c ON c.course_id = o.course_id;
