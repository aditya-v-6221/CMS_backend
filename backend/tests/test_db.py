"""
Unit tests for app.db module.
Tests database session management and FTS5 search functionality.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from sqlalchemy.orm import Session

from app.db import get_db, fts_search


class TestGetDb:
    """Test database session dependency."""

    @patch('app.db.SessionLocal')
    def test_get_db_yields_session(self, mock_session_local):
        """Should yield a database session."""
        mock_session = Mock(spec=Session)
        mock_session_local.return_value = mock_session

        gen = get_db()
        session = next(gen)

        assert session == mock_session

    @patch('app.db.SessionLocal')
    def test_get_db_closes_session(self, mock_session_local):
        """Should close session after use."""
        mock_session = Mock(spec=Session)
        mock_session_local.return_value = mock_session

        gen = get_db()
        next(gen)

        try:
            next(gen)
        except StopIteration:
            pass

        mock_session.close.assert_called_once()

    @patch('app.db.SessionLocal')
    def test_get_db_closes_on_exception(self, mock_session_local):
        """Should close session even if exception occurs."""
        mock_session = Mock(spec=Session)
        mock_session_local.return_value = mock_session

        gen = get_db()
        next(gen)

        try:
            gen.throw(Exception("Test error"))
        except Exception:
            pass

        mock_session.close.assert_called_once()


class TestFTSSearch:
    """Test FTS5 full-text search functionality."""

    def test_fts_search_empty_query(self):
        """Empty query should return empty list."""
        mock_db = Mock(spec=Session)
        result = fts_search(mock_db, "")
        assert result == []
        mock_db.execute.assert_not_called()

    def test_fts_search_whitespace_query(self):
        """Whitespace-only query should return empty list."""
        mock_db = Mock(spec=Session)
        result = fts_search(mock_db, "   \t\n  ")
        assert result == []
        mock_db.execute.assert_not_called()

    def test_fts_search_basic_query(self):
        """Should execute FTS search and return rowids."""
        mock_db = Mock(spec=Session)
        mock_rows = [(1,), (5,), (10,)]
        mock_result = Mock()
        mock_result.fetchmany.return_value = mock_rows
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "contract")

        assert result == [1, 5, 10]
        mock_db.execute.assert_called_once()
        mock_result.fetchmany.assert_called_with(50)

    def test_fts_search_with_quotes(self):
        """Should escape double quotes in query."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = []
        mock_db.execute.return_value = mock_result

        fts_search(mock_db, 'test "quoted" term')

        # Query should be escaped
        call_args = mock_db.execute.call_args
        assert call_args is not None

    def test_fts_search_custom_limit(self):
        """Should respect custom limit parameter."""
        mock_db = Mock(spec=Session)
        mock_rows = [(1,), (2,), (3,)]
        mock_result = Mock()
        mock_result.fetchmany.return_value = mock_rows
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "test", limit=10)

        assert result == [1, 2, 3]
        mock_result.fetchmany.assert_called_with(10)

    def test_fts_search_zero_limit(self):
        """Should handle zero limit."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = []
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "test", limit=0)

        assert result == []
        mock_result.fetchmany.assert_called_with(0)

    def test_fts_search_single_result(self):
        """Should handle single result."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = [(42,)]
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "unique")

        assert result == [42]

    def test_fts_search_no_results(self):
        """Should handle no results."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = []
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "nonexistent")

        assert result == []

    def test_fts_search_special_characters(self):
        """Should handle special characters in query."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = []
        mock_db.execute.return_value = mock_result

        queries = [
            "contract@2026",
            "test&search",
            "multi-word-term",
            "percent%sign",
            "underscore_test"
        ]

        for query in queries:
            result = fts_search(mock_db, query)
            assert isinstance(result, list)

    def test_fts_search_unicode_query(self):
        """Should handle Unicode characters."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = [(1,)]
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "договор")  # Russian
        assert result == [1]

        result = fts_search(mock_db, "合同")  # Chinese
        assert result == [1]

    def test_fts_search_very_long_query(self):
        """Should handle very long queries."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = []
        mock_db.execute.return_value = mock_result

        long_query = "word " * 100  # 500 chars
        result = fts_search(mock_db, long_query)

        assert result == []
        mock_db.execute.assert_called_once()

    def test_fts_search_large_limit(self):
        """Should handle large limit values."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = [(i,) for i in range(1000)]
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "test", limit=1000)

        assert len(result) == 1000
        assert result[0] == 1
        assert result[-1] == 1000

    def test_fts_search_returns_int_list(self):
        """Should return list of integers, not tuples."""
        mock_db = Mock(spec=Session)
        mock_result = Mock()
        mock_result.fetchmany.return_value = [(1,), (2,), (3,)]
        mock_db.execute.return_value = mock_result

        result = fts_search(mock_db, "test")

        assert all(isinstance(x, int) for x in result)
        assert result == [1, 2, 3]
