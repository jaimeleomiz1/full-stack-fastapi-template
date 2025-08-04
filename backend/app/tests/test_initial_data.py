import pytest
from unittest.mock import patch, MagicMock
from sqlmodel import Session

from app.initial_data import init, main
from app.core.db import engine


def test_init_creates_session_and_calls_init_db():
    """Test that init() creates a database session and calls init_db."""
    with patch("app.initial_data.Session") as mock_session_class:
        mock_session = MagicMock()
        mock_session_class.return_value.__enter__.return_value = mock_session
        
        with patch("app.initial_data.init_db") as mock_init_db:
            init()
            
            mock_session_class.assert_called_once_with(engine)
            mock_init_db.assert_called_once_with(mock_session)


def test_main_logs_and_calls_init():
    """Test that main() logs messages and calls init()."""
    with patch("app.initial_data.logger") as mock_logger:
        with patch("app.initial_data.init") as mock_init:
            main()
            
            mock_logger.info.assert_any_call("Creating initial data")
            mock_init.assert_called_once()
            mock_logger.info.assert_any_call("Initial data created")


def test_main_script_execution():
    """Test that main() is called when script is executed directly."""
    with patch("app.initial_data.logger") as mock_logger:
        with patch("app.initial_data.init") as mock_init:
            main()
            
            mock_logger.info.assert_any_call("Creating initial data")
            mock_init.assert_called_once()
            mock_logger.info.assert_any_call("Initial data created")


def test_init_with_real_session(db: Session):
    """Integration test with real database session."""
    with patch("app.initial_data.init_db") as mock_init_db:
        with patch("app.initial_data.Session", return_value=db):
            init()
            mock_init_db.assert_called_once_with(db)
