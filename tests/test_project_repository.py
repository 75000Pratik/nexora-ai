from unittest.mock import Mock

import pytest

from app.repositories.project_repository import ProjectRepository


def test_delete_rolls_back_when_commit_fails():
    db = Mock()
    db.commit.side_effect = RuntimeError("Database commit failed")

    repository = ProjectRepository(db)
    project = Mock()

    with pytest.raises(RuntimeError, match="Database commit failed"):
        repository.delete(project)

    db.delete.assert_called_once_with(project)
    db.commit.assert_called_once()
    db.rollback.assert_called_once()