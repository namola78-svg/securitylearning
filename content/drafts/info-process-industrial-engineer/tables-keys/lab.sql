-- Original fictional equipment inspection teaching example. SQLite :memory: only.
PRAGMA foreign_keys = ON;
CREATE TABLE device (
  asset_code TEXT NOT NULL PRIMARY KEY,
  serial_no TEXT NOT NULL UNIQUE,
  label TEXT NOT NULL
);
CREATE TABLE inspection (
  asset_code TEXT NOT NULL REFERENCES device(asset_code),
  cycle TEXT NOT NULL,
  reading TEXT NOT NULL,
  PRIMARY KEY (asset_code, cycle)
);
INSERT INTO device VALUES ('D10','SN-501','온도계'),('D20','SN-502','온도계');
INSERT INTO inspection VALUES ('D10','2026-10','정상'),('D10','2026-11','정상'),('D20','2026-10','재점검');
