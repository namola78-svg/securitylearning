-- 자체 작성 수강·성적 비교. SQLite에서 실행한 SELECT 12문장. PostgreSQL 미실행.

-- Q1 일반 SELECT는 중복을 유지
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')) SELECT course FROM r ORDER BY course;

-- Q2 DISTINCT 투영
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')) SELECT DISTINCT course FROM r ORDER BY course;

-- Q3 중복 튜플을 포함한 SQL 입력
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B'),('s2','A')) SELECT student,course FROM r ORDER BY student,course;

-- Q4 전체 출력 열로 DISTINCT
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B'),('s2','A')) SELECT DISTINCT student,course FROM r ORDER BY student,course;

-- Q5 다중 매칭 JOIN
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')), c(course,title) AS (VALUES ('A','DB'),('A','DB2'),('B','NET')) SELECT r.student,r.course,c.title FROM r JOIN c ON r.course=c.course ORDER BY r.student,r.course,c.title;

-- Q6 제목을 버리고 DISTINCT하면 매칭 차이가 숨겨짐
WITH r(student,course) AS (VALUES ('s1','A'),('s1','B'),('s2','A'),('s3','B')), c(course,title) AS (VALUES ('A','DB'),('A','DB2'),('B','NET')) SELECT DISTINCT r.student,r.course FROM r JOIN c ON r.course=c.course ORDER BY r.student,r.course;

-- Q7 = NULL은 NULL 찾기가 아님
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score = NULL ORDER BY student;

-- Q8 IS NULL로 NULL 검사
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score IS NULL ORDER BY student;

-- Q9 NOT도 UNKNOWN을 TRUE로 만들지 않음
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE NOT(score = 90) ORDER BY student;

-- Q10 p OR NOT p가 NULL 행을 포함하지 않음
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT student FROM g WHERE score = 90 OR NOT(score = 90) ORDER BY student;

-- Q11 DISTINCT의 NULL 중복 판정
WITH g(student,score) AS (VALUES ('s1',90),('s2',NULL),('s3',0),('s4',NULL)) SELECT DISTINCT score FROM g ORDER BY CASE WHEN score IS NULL THEN 0 ELSE 1 END,score;

-- Q12 값 비교와 NULL 검사 구분
SELECT NULL = NULL, NULL IS NULL, NOT(NULL = 90), (NULL = 90) OR NOT(NULL = 90);
