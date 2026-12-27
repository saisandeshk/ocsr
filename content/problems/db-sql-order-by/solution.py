SELECT title, due, priority
FROM tasks
ORDER BY due NULLS LAST, priority DESC, id;
