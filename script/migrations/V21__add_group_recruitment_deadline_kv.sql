INSERT INTO key_value (key, value, writing_permission_level)
VALUES ('group-recruitment-deadline', '', 1000)
ON CONFLICT (key) DO NOTHING;
