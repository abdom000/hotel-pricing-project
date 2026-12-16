"""Alembic runs this file whenever update_tables() in database.py is called."""

from alembic import context

context.configure(connection=context.config.attributes["connection"])
context.run_migrations()
