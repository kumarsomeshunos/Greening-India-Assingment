-- Seed data for local development and testing.
-- Password for all seed users is: password123
-- bcrypt hash generated with cost 12.

DO $$
DECLARE
    user_id   UUID := 'a0000000-0000-0000-0000-000000000001';
    project_id UUID := 'b0000000-0000-0000-0000-000000000001';
BEGIN
    -- Skip if seed data already exists
    IF EXISTS (SELECT 1 FROM users WHERE id = user_id) THEN
        RAISE NOTICE 'Seed data already present, skipping.';
        RETURN;
    END IF;

    INSERT INTO users (id, name, email, password) VALUES (
        user_id,
        'Test User',
        'test@example.com',
        '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4oLnKL7pxK'
    );

    INSERT INTO projects (id, name, description, owner_id) VALUES (
        project_id,
        'Demo Project',
        'A sample project with tasks in different states.',
        user_id
    );

    INSERT INTO tasks (title, description, status, priority, project_id, assignee_id) VALUES
        ('Set up the project repo',     'Create GitHub repo and push initial code.',  'done',        'high',   project_id, user_id),
        ('Design the database schema',  'ER diagram and migration files.',             'in_progress', 'high',   project_id, user_id),
        ('Write API documentation',     'Document all endpoints with examples.',       'todo',        'medium', project_id, NULL);
END;
$$;
