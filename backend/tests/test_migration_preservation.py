from uuid import uuid4

import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from app.core.config import ROOT

pytestmark = pytest.mark.integration


def test_master_cv_upgrade_preserves_tracker_notes_and_history(migrated_engine):
    schema = f"jh_migration_{uuid4().hex}"
    config = Config(str(ROOT / "backend/alembic.ini"))
    with migrated_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        config.attributes["connection"] = connection
        command.upgrade(config, "0004_application_tracker")
        job_id = connection.scalar(
            text(
                "INSERT INTO job_postings (title, company, description, location, remote, "
                "required_skills, experience_years, source_id) VALUES ('Fictional job', "
                "'Example', 'Fictional text', '', false, '[]', 0, 1) RETURNING id"
            )
        )
        application_id = connection.scalar(
            text(
                "INSERT INTO job_applications (job_id, status, notes, draft) "
                "VALUES (:job_id, 'interview', 'Preserve notes', 'Preserve legacy draft') "
                "RETURNING id"
            ),
            {"job_id": job_id},
        )
        connection.execute(
            text(
                "INSERT INTO application_events (application_id, status, changed_fields) "
                "VALUES (:id, 'interview', '[\"status\"]')"
            ),
            {"id": application_id},
        )
        tables = ("job_postings", "job_applications", "application_events")
        before = {
            table: connection.execute(text(f"SELECT to_jsonb(t) FROM {table} t ORDER BY id")).all()
            for table in tables
        }
        command.upgrade(config, "head")
        command.check(config)
        after = {
            table: connection.execute(text(f"SELECT to_jsonb(t) FROM {table} t ORDER BY id")).all()
            for table in tables
        }
        # Additive columns may appear, but every pre-existing value must remain exact.
        for table in tables:
            assert len(after[table]) == len(before[table])
            for old, new in zip(before[table], after[table], strict=True):
                assert old[0] == {key: new[0][key] for key in old[0]}
        assert after["job_applications"][0][0]["cv_id"] is None
        assert connection.scalar(text("SELECT count(*) FROM master_cv")) == 0
        assert connection.scalar(text("SELECT count(*) FROM application_drafts")) == 0
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))


def test_upgrade_preserves_foundation_data(migrated_engine):
    schema = f"jh_migration_{uuid4().hex}"
    config = Config(str(ROOT / "backend/alembic.ini"))
    with migrated_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        config.attributes["connection"] = connection
        command.upgrade(config, "0001_foundation")
        connection.execute(
            text(
                "INSERT INTO candidate_profiles "
                "(id, skills, experience_years, preferred_location, prefer_remote) "
                "VALUES (1, '[\"python\"]', 0, '', true)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO job_postings (title, company, description, location, remote, "
                "required_skills, experience_years, source_id) "
                "VALUES ('Example opening', 'Example Labs', 'Fictional migration fixture', "
                "'Example City', true, '[\"python\"]', 0, 1)"
            )
        )
        created = connection.scalar(text("SELECT created_at FROM job_postings"))
        command.upgrade(config, "head")
        row = connection.execute(
            text("SELECT title, first_discovered_at, workplace_type FROM job_postings")
        ).one()
        assert (
            row.title == "Example opening"
            and row.first_discovered_at == created
            and row.workplace_type == "remote"
        )
        assert (
            connection.scalar(text("SELECT experience_years FROM candidate_profiles WHERE id = 1"))
            == 0
        )
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))


def test_argentina_upgrade_preserves_sprint2_profile_jobs_and_scores(migrated_engine):
    schema = f"jh_migration_{uuid4().hex}"
    config = Config(str(ROOT / "backend/alembic.ini"))
    with migrated_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        config.attributes["connection"] = connection
        command.upgrade(config, "2e57c63bd9b7")
        connection.execute(
            text(
                "INSERT INTO candidate_profiles "
                "(id, skills, experience_years, preferred_location, prefer_remote) "
                "VALUES (1, '[\"python\"]', 0, 'Example City', true)"
            )
        )
        job_id = connection.scalar(
            text(
                "INSERT INTO job_postings (title, company, description, location, remote, "
                "required_skills, experience_years, source_id) VALUES ('Example job', "
                "'Example Labs', 'Fictional fixture', 'Example City', true, '[]', 0, 1) "
                "RETURNING id"
            )
        )
        connection.execute(
            text(
                "INSERT INTO match_scores (job_id, candidate_id, score, skill_score, "
                "experience_score, location_score, matched_skills, missing_skills, "
                "algorithm_version) VALUES (:id, 1, 80, 100, 0, 100, '[]', '[]', "
                "'deterministic-v1.1')"
            ),
            {"id": job_id},
        )
        command.upgrade(config, "0003_argentina_first")
        assert connection.scalar(text("SELECT score FROM match_scores")) == 80
        assert connection.scalar(text("SELECT professional FROM candidate_profiles")) is None
        assert connection.scalar(text("SELECT compatibility FROM job_postings")) == "review_needed"
        assert connection.scalar(text("SELECT count(*) FROM job_postings")) == 1
        connection.execute(
            text("UPDATE candidate_profiles SET professional = '{\"schema_version\": 1}'")
        )
        connection.execute(
            text(
                "INSERT INTO search_preferences (id, roles, technologies, locations, "
                "max_experience_years, deprioritize_senior) VALUES (1, '[]', '[]', '[]', 7, true)"
            )
        )
        tables = ("candidate_profiles", "search_preferences", "job_postings", "match_scores")
        snapshots = [
            connection.execute(text(f"SELECT to_jsonb(row) FROM {table} AS row ORDER BY id")).all()
            for table in tables
        ]
        assert all(snapshots)
        command.upgrade(config, "head")
        for table, before in zip(tables, snapshots, strict=True):
            assert (
                connection.execute(
                    text(f"SELECT to_jsonb(row) FROM {table} AS row ORDER BY id")
                ).all()
                == before
            )
        assert connection.scalar(text("SELECT count(*) FROM job_applications")) == 0
        assert connection.scalar(text("SELECT count(*) FROM application_events")) == 0
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
