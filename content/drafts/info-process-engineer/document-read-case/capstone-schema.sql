-- 자체 작성 교육 자료. SQLite 메모리 DB에서만 검증한다.
PRAGMA foreign_keys = ON;
CREATE TABLE offering(offering_id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE enrollment(
 learner_id TEXT NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id),
 status TEXT NOT NULL CHECK(status IN ('ACTIVE','CANCELLED')),
 PRIMARY KEY(learner_id,offering_id)
);
CREATE TABLE document(
 document_id TEXT PRIMARY KEY NOT NULL,
 offering_id TEXT NOT NULL REFERENCES offering(offering_id)
);
CREATE TABLE document_grant(
 learner_id TEXT NOT NULL,
 document_id TEXT NOT NULL REFERENCES document(document_id),
 allowed INTEGER NOT NULL CHECK(allowed IN (0,1)),
 PRIMARY KEY(learner_id,document_id)
);
INSERT INTO offering VALUES ('O1'),('O2');
INSERT INTO enrollment VALUES ('s1','O1','ACTIVE'),('s1','O2','CANCELLED'),('s2','O1','ACTIVE');
INSERT INTO document VALUES ('DOC-0001','O1'),('DOC-0002','O2');
INSERT INTO document_grant VALUES ('s1','DOC-0001',1),('s1','DOC-0002',1),('s2','DOC-0001',0);
