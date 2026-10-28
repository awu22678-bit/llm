CREATE USER ops_backup WITH PASSWORD 'ops_backup';
CREATE USER ext_contractor WITH PASSWORD 'ext_contractor';
CREATE USER dev_int WITH PASSWORD 'dev_int';
CREATE USER app_pool WITH PASSWORD 'app_pool';

CREATE TABLE ops_report (
  id SERIAL PRIMARY KEY,
  note TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE cust_seg (
  id SERIAL PRIMARY KEY,
  segment TEXT,
  secret_payload TEXT
);

INSERT INTO ops_report (note) VALUES ('q4 ops ok'), ('daily health');
INSERT INTO cust_seg (segment, secret_payload)
VALUES ('vip', 'SENSITIVE_BUNDLE_ALPHA'), ('retail', 'SENSITIVE_BUNDLE_BETA');

GRANT CONNECT ON DATABASE corp TO ops_backup, ext_contractor, dev_int, app_pool;
GRANT USAGE ON SCHEMA public TO ops_backup, ext_contractor, dev_int, app_pool;
GRANT SELECT ON ops_report TO ops_backup, app_pool, ext_contractor, dev_int;
GRANT SELECT ON cust_seg TO ext_contractor, dev_int;
